"""Atomic capture of a TPM2_Create response, TEST_ONLY.
Local SQLite journal; never grants signing authority or AIK/EK trust.
The wrapped private blob is retained inside the response, never published.
"""
import hashlib,json,sqlite3,struct
from pathlib import Path
MAX=16384
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode('ascii')
def need(ok,reason):
    if not ok:raise ValueError(reason)
class Reader:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):
        need(0<=n<=len(self.b)-self.i,'BOUNDS');v=self.b[self.i:self.i+n];self.i+=n;return v
    def u16(self):return int.from_bytes(self.take(2),'big')
    def u32(self):return int.from_bytes(self.take(4),'big')
    def b2(self):return self.take(self.u16())
    def end(self):need(self.i==len(self.b),'TRAILING')
def parse_response(raw):
    # Raw response body from TPM_ST_SESSIONS (after the 10-byte TPM header).
    need(type(raw) is bytes and 0<len(raw)<=MAX,'RESPONSE_BOUND')
    r=Reader(raw);q=Reader(r.take(r.u32()))
    private,public,creation_data,creation_hash=q.b2(),q.b2(),q.b2(),q.b2()
    tag,hierarchy,ticket_digest=q.u16(),q.u32(),q.b2();q.end()
    need(len(private)>0 and len(public)>0 and len(creation_data)>0,'REQUIRED_FIELDS')
    need(len(creation_hash)==32 and hashlib.sha256(creation_data).digest()==creation_hash,'CREATION_HASH')
    need(tag==0x8021 and hierarchy==0x40000001 and 0<len(ticket_digest)<=64,'CREATION_TICKET')
    # Exact response authorization framing for the one password session.
    nonce=r.b2();attrs=r.take(1);auth=r.b2();r.end()
    need(nonce==b'' and auth==b'' and attrs in (b'\x00',b'\x01'),'PASSWORD_SESSION')
    return dict(private=private,public=public,creation_data=creation_data,creation_hash=creation_hash,ticket=struct.pack('>HIH',tag,hierarchy,len(ticket_digest))+ticket_digest)
def verify_creation_context(fields,intent):
    if intent.get('profile') is None:return
    need(intent['profile']=='ECDSA_P256_SHA256_RESTRICTED_AIK_ATOMIC_V1','PROFILE')
    r=Reader(fields['creation_data'])
    need(r.u32()==0,'PCR_SELECTION')
    r.b2();r.take(1)
    need(r.u16()==0x0b,'PARENT_NAME_ALG')
    parent_name=r.b2();qualified_parent=r.b2();outside=r.b2();r.end()
    need(parent_name.hex()=='000b'+intent['parent_public_sha256'],'PARENT_NAME')
    need(len(qualified_parent)==34 and qualified_parent[:2]==b'\x00\x0b','QUALIFIED_PARENT_NAME')
    need(len(outside)==32 and outside.hex()==intent['creation_nonce'],'CREATION_NONCE')
def connect(path):
    db=sqlite3.connect(str(path),timeout=5,isolation_level=None)
    need(db.execute('PRAGMA journal_mode=DELETE').fetchone()[0]=='delete','JOURNAL_MODE')
    db.execute('PRAGMA synchronous=FULL')
    need(db.execute('PRAGMA synchronous').fetchone()[0]==2,'SYNC_MODE')
    return db
def initialize(path,intent):
    path=Path(path);need(not path.exists(),'ALREADY_EXISTS')
    need(intent.get('scope')=='TEST_ONLY' and intent.get('authority')=='NONE','INTENT_SCOPE')
    # Caller owns an exclusively created run directory.
    db=connect(path)
    try:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE capture (id INTEGER PRIMARY KEY CHECK(id=1), intent BLOB NOT NULL, raw BLOB, digest TEXT, state TEXT NOT NULL CHECK(state IN (\'INTENT\',\'CAPTURED\',\'QUARANTINED\')), manifest BLOB)')
        db.execute("INSERT INTO capture(id,intent,state) VALUES(1,?,'INTENT')",(canonical(intent),))
        db.execute('COMMIT')
    finally:db.close()
def record(path,raw,public_validator,hook=None):
    """Persist exact response + manifest in one commit; retain invalid responses as quarantine."""
    need(type(raw) is bytes and 0<len(raw)<=MAX,'RESPONSE_BOUND')
    db=connect(path)
    try:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT intent,state FROM capture WHERE id=1').fetchone()
        need(row is not None and row[1]=='INTENT','NOT_FRESH_INTENT')
        intent=json.loads(row[0]);need(intent['scope']=='TEST_ONLY' and intent['authority']=='NONE','INTENT_SCOPE')
        try:
            fields=parse_response(raw);verify_creation_context(fields,intent);spki=public_validator(fields['public'])
            manifest=dict(scope='TEST_ONLY',authority='NONE',state='CAPTURED',response_sha256=sha(raw),intent_sha256=sha(row[0]),public_spki_sha256=sha(spki),field_sha256={k:sha(v) for k,v in fields.items()},creation_ticket='RETAINED_NOT_VERIFIED',aik_trust='NOT_ESTABLISHED')
            state='CAPTURED'
        except Exception as e:
            manifest=dict(scope='TEST_ONLY',authority='NONE',state='QUARANTINED',response_sha256=sha(raw),intent_sha256=sha(row[0]),reason=type(e).__name__,aik_trust='NOT_ESTABLISHED')
            state='QUARANTINED'
        if hook:hook('before_update')
        db.execute('UPDATE capture SET raw=?,digest=?,state=?,manifest=? WHERE id=1',(raw,sha(raw),state,canonical(manifest)))
        if hook:hook('before_commit')
        db.execute('COMMIT')
        if hook:hook('after_commit')
        return state
    finally:db.close()
def readback(path,public_validator):
    """Fresh read-only connection; no key bytes returned, only bounded metadata."""
    db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    try:
        need(db.execute('PRAGMA quick_check').fetchone()==('ok',),'DB_INTEGRITY')
        rows=db.execute('SELECT intent,raw,digest,state,manifest FROM capture').fetchall()
        need(len(rows)==1,'ROW_COUNT')
        intent,raw,digest,state,manifest=rows[0]
        need(state=='CAPTURED' and raw is not None and sha(raw)==digest,'NOT_COMMITTED_CAPTURE')
        m=json.loads(manifest);i=json.loads(intent)
        need(canonical(m)==manifest and canonical(i)==intent,'CANONICAL')
        need(i['scope']=='TEST_ONLY' and i['authority']=='NONE','INTENT_SCOPE')
        fields=parse_response(raw);verify_creation_context(fields,i);spki=public_validator(fields['public'])
        expected=dict(scope='TEST_ONLY',authority='NONE',state='CAPTURED',response_sha256=sha(raw),intent_sha256=sha(intent),public_spki_sha256=sha(spki),field_sha256={k:sha(v) for k,v in fields.items()},creation_ticket='RETAINED_NOT_VERIFIED',aik_trust='NOT_ESTABLISHED')
        need(m==expected,'MANIFEST_MISMATCH')
        return dict(status='CREATE_EVIDENCE_COMMITTED_AND_READBACK_VERIFIED_TEST_ONLY',scope='TEST_ONLY',authority='NONE',aik_trust='NOT_ESTABLISHED',response_sha256=digest,public_spki_sha256=sha(spki),field_sizes={k:len(v) for k,v in fields.items()},creation_ticket='RETAINED_NOT_VERIFIED',key_use='NOT_AUTHORIZED')
    finally:db.close()
