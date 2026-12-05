"""Offline R22.31-pattern adapter for normal receipt-key rotation, TEST_ONLY.
Separate typed journal; does not invoke or change TPM_CLEAR_RECOVERY.
The supplied genesis and custodian pin must be trusted independently. Valid-prefix
rollback remains possible. No runtime signer fencing, real keys or TPM access.
"""
import os
import tempfile
from pathlib import Path
from contextlib import contextmanager
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.hazmat.primitives import hashes, serialization
from epoch_transition import canonical, sha, parse, verify, need, Rejected, p256, verify_p256, N

TYPE='RECEIPT_SIGNER_ROTATION'
PROFILE='ARIO-R22.31-ROTATION-JOURNAL-TEST-v1'
ZERO='0'*64
MAX_JOURNAL=16*1024*1024

def sync_directory(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def durable_replace(path,data):
    # Caller holds the same separate lock inode through publication and sync.
    # Logical append: preserve every verified prior byte; no in-place writes.
    need(len(data)<=MAX_JOURNAL,'JOURNAL_SIZE')
    fd,name=tempfile.mkstemp(prefix=path.name+'.pending-',dir=path.parent)
    try:
        try:
            view=memoryview(data)
            while view:
                n=os.write(fd,view)
                if n<=0:raise OSError('short journal write')
                view=view[n:]
            os.fsync(fd)
        finally:os.close(fd)
        os.replace(name,path)
        sync_directory(path.parent)
    finally:
        # Only our own uninstalled temp on ordinary exception. A killed process
        # may leave an orphan; never promote it or truncate an existing journal.
        try:os.unlink(name)
        except FileNotFoundError:pass

def sync_retained(path):
    # A previous writer may have exited after replace, before directory fsync.
    # Do not acknowledge a replay until the retained file and name are synced.
    with path.open('rb') as f:os.fsync(f.fileno())
    sync_directory(path.parent)


def journal_bytes(obj):
    # R22.31 framing: trailing LF. Inner candidate hashes remain unframed.
    return canonical(obj)+b'\n'

def request(bundle):
    return {'type':TYPE,'bundle':bundle}

def request_hash(req):return sha(journal_bytes(req))

def sign_receipt(key,body):
    r,s=utils.decode_dss_signature(key.sign(journal_bytes(body),ec.ECDSA(hashes.SHA256())))
    return (r.to_bytes(32,'big')+min(s,N-s).to_bytes(32,'big')).hex()

class Journal:
    def __init__(self,path,genesis,role_pins,custodian_spki):
        self.path=Path(path);self.genesis=genesis;self.pins=role_pins
        self.custodian_spki=custodian_spki;self.public=p256(custodian_spki)
    @contextmanager
    def lock(self):
        import fcntl  # Only the POSIX writer needs an OS file lock.
        with self.path.with_suffix('.lock').open('a+b') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            try:yield
            finally:fcntl.flock(f,fcntl.LOCK_UN)
    def _read(self):
        # Explicitly initialized disposable file required; never silently bootstrap.
        with self.path.open('rb') as f:raw=f.read(MAX_JOURNAL+1)
        need(len(raw)<=MAX_JOURNAL,'JOURNAL_SIZE')
        need(not raw or raw.endswith(b'\n'),'TRUNCATED_JOURNAL')
        floor=self.genesis;prev=ZERO;records=[];seen=set()
        for i,line in enumerate(raw.splitlines(),1):
            # Record contains both previous/next floor; bound separately from candidate.
            import json
            try:record=json.loads(line)
            except (ValueError,UnicodeError) as e:raise Rejected('JOURNAL_JSON') from e
            need(canonical(record)==line,'JOURNAL_CANONICAL')
            need(type(record) is dict and set(record)=={'body','signature'},'RECORD_SCHEMA')
            b=record['body'];need(type(b) is dict and set(b)=={'profile','sequence','previous_record','request','request_sha256','committed_at','next_floor','authority'},'RECORD_BODY')
            need(b['profile']==PROFILE and b['authority']=='NONE' and type(b['sequence']) is int and b['sequence']==i and b['previous_record']==prev,'JOURNAL_CHAIN')
            req=b['request'];need(type(req) is dict and set(req)=={'type','bundle'} and req['type']==TYPE,'EVENT_TYPE')
            need(request_hash(req)==b['request_sha256'],'REQUEST_HASH')
            try:verify_p256(self.public,record['signature'],journal_bytes(b))
            except InvalidSignature as e:raise Rejected('CUSTODIAN_SIGNATURE') from e
            candidate=verify(canonical(req['bundle']),floor,self.pins,b['committed_at'])
            nonce=req['bundle']['transition']['nonce'];need(nonce not in seen,'DUPLICATE_NONCE');seen.add(nonce)
            need(candidate['next_floor']==b['next_floor'],'NEXT_FLOOR')
            floor=candidate['next_floor'];prev=sha(journal_bytes(record));records.append(record)
        return floor,prev,records
    def read(self):
        with self.lock():return self._read()
    def commit(self,req,key,now,*,crash_after_commit=False):
        # Custodian key is a disposable fixture, NOT an added governance voter.
        need(type(req) is dict and set(req)=={'type','bundle'} and req['type']==TYPE,'EVENT_TYPE')
        need(key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo).hex()==self.custodian_spki,'CUSTODIAN_PIN')
        # Freeze input bytes before checking/reusing.
        req=request(parse(canonical(req['bundle'])))
        b=req['bundle'];need(type(b) is dict and type(b.get('transition')) is dict,'REQUEST_SCHEMA')
        nonce=b['transition'].get('nonce');from epoch_transition import hexbytes
        hexbytes(nonce,32);h=request_hash(req)
        with self.lock():
            floor,prev,records=self._read()
            for r in records:
                old=r['body']
                if old['request']['bundle']['transition']['nonce']==nonce:
                    need(old['request_sha256']==h,'NONCE_REUSE_DIFFERENT_REQUEST')
                    sync_retained(self.path)
                    return journal_bytes(r),True
            c=verify(canonical(req['bundle']),floor,self.pins,now)
            body={'profile':PROFILE,'sequence':len(records)+1,'previous_record':prev,'request':req,'request_sha256':h,'committed_at':now,'next_floor':c['next_floor'],'authority':'NONE'}
            record={'body':body,'signature':sign_receipt(key,body)}
            data=journal_bytes(record)
            durable_replace(self.path,b''.join(journal_bytes(r) for r in records)+data)
            if crash_after_commit:os._exit(99)
            return data,False
