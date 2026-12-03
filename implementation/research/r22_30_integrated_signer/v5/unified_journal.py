"""Synthetic interleaving adapter; not a live R22.30 signer or TPM protocol.
Reuses v3 transition verification and durable publication. A single cooperative
lock guards both event types and all simulated signing effects. AUTHORITY NONE.
"""
import copy
from pathlib import Path
from contextlib import contextmanager
import json
import os
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from epoch_transition import (canonical,sha,parse,need,Rejected,verify,p256,
                              verify_p256,hexbytes,uint,ROLES,validate_floor)
from rotation_journal import (durable_replace,sync_retained,journal_bytes,
                              sign_receipt,MAX_JOURNAL, ZERO)
from historical_attribution import verify_receipt, LEGACY

PROFILE='ARIO-UNIFIED-SIGNER-JOURNAL-TEST-v1'
OP='ARIO-UNIFIED-OPERATION-TEST-v1'
PLANNER_OP='ARIO-PLANNER-SOURCE-REVIEW-RECEIPT-TEST-v1'
DECISION_OP='ARIO-PLANNER-DECISION-LOCAL-LAB-v1'
RECEIPT='ARIO-UNIFIED-RECEIPT-TEST-v1'
ROTATE='RECEIPT_SIGNER_ROTATION'
RESERVE='OPERATION_RESERVED'
COMPLETE='OPERATION_COMMITTED'

def spki(key):
    return key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo).hex()

def proof_message(role,decision,statement):
    return canonical(dict(domain=OP,role=role,decision=decision,statement_sha256=sha(canonical(statement))))

def validate_operation(bundle,floor,pins,identity,now):
    validate_floor(floor)
    need(type(identity) is str and bool(identity.strip()), "OP_SCOPE")
    need(type(bundle) is dict and set(bundle)=={'statement','proofs'},'OP_BUNDLE')
    s=bundle['statement'];need(type(s) is dict and set(s)=={'profile','scope','authority','identity','operation_epoch','signer_epoch','generation','previous','floor_sha256','nonce','payload_sha256','issued_at','expires_at'},'OP_SCHEMA')
    need(s['profile'] in (OP, PLANNER_OP, DECISION_OP) and s['scope']=='TEST_ONLY' and s['authority']=='NONE' and s['identity']==identity,'OP_SCOPE')
    need(type(s['operation_epoch']) is int and s['operation_epoch']==1 and type(s['signer_epoch']) is int and s['signer_epoch']==floor['epoch'],'OP_EPOCH')
    need(uint(s['generation']) and s['generation']==floor['generation']+1 and s['previous']==floor['head'] and s['floor_sha256']==sha(canonical(floor)),'OP_STALE_FLOOR')
    for k in ('nonce','payload_sha256'):hexbytes(s[k],32)
    need(uint(now) and uint(s['issued_at']) and uint(s['expires_at']) and s['issued_at']<=now<s['expires_at'] and 0<s['expires_at']-s['issued_at']<=900,'OP_FRESHNESS')
    need(type(pins) is dict and set(pins)==ROLES and sha(canonical(pins))==floor['role_registry_sha256'],'OP_ROLE_PIN')
    keys={r:hexbytes(p,32) for r,p in pins.items()};need(len(set(keys.values()))==len(ROLES),'OP_ROLE_ALIAS')
    proofs=bundle['proofs'];need(type(proofs) is list and len(proofs)==len(ROLES),'OP_PROOF_COUNT')
    for p,role in zip(proofs,sorted(ROLES)):
        decision='APPROVE' if role.endswith('_GOVERNANCE') else 'PRESENT'
        need(type(p) is dict and set(p)=={'role','decision','signature'} and p['role']==role and p['decision']==decision,'OP_CONSENT')
        try:Ed25519PublicKey.from_public_bytes(keys[role]).verify(hexbytes(p['signature'],64),proof_message(role,decision,s))
        except InvalidSignature as e:raise Rejected('OP_PROOF') from e
    return s

def receipt_body(bundle,floor):
    s=bundle['statement']
    return dict(profile=RECEIPT,scope='TEST_ONLY',authority='NONE',statement=s,
                authorization_sha256=sha(canonical(bundle)),signer_epoch=floor['epoch'],
                signer_spki_sha256=sha(bytes.fromhex(floor['signer_spki'])),prior_transition=floor['prior_transition'])

def validate_new_receipt(receipt,bundle,floor):
    expected=receipt_body(bundle,floor)
    need(type(receipt) is dict and set(receipt)==set(expected)|{'signature'},'RECEIPT_SCHEMA')
    need(canonical({k:v for k,v in receipt.items() if k!='signature'})==canonical(expected),'RECEIPT_BINDING')
    try:verify_p256(p256(floor['signer_spki']),receipt['signature'],canonical(expected))
    except InvalidSignature as e:raise Rejected('RECEIPT_SIGNATURE') from e

def receipt_sign(key,body):
    # Existing signing helper uses journal framing, whereas this distinct receipt
    # protocol signs unframed canonical bytes.
    from cryptography.hazmat.primitives.asymmetric import ec,utils
    from cryptography.hazmat.primitives import hashes
    from epoch_transition import N
    r,s=utils.decode_dss_signature(key.sign(canonical(body),ec.ECDSA(hashes.SHA256())))
    return (r.to_bytes(32,'big')+min(s,N-s).to_bytes(32,'big')).hex()

class Unified:
    def __init__(self,path,genesis,pins,custodian_spki,*,identity,legacy_receipts=(),legacy_manifest_sha256, legacy_genesis=ZERO, native_legacy=None):
        self.path=Path(path);self.genesis=copy.deepcopy(genesis);self.pins=copy.deepcopy(pins)
        self.custodian_spki=custodian_spki;self.public=p256(custodian_spki)
        # All anchor inputs are assumed authenticated by caller, not discovered here.
        self.identity=identity;self.legacy=tuple(legacy_receipts)
        need(sha(canonical([sha(x) for x in self.legacy]))==legacy_manifest_sha256,'LEGACY_MANIFEST_PIN')
        self.legacy_manifest=legacy_manifest_sha256
        need(self.genesis['epoch']==1 and self.genesis['generation']==len(self.legacy) and self.genesis['prior_transition']==ZERO and self.genesis['retired_spki_sha256']==[],'GENESIS')
        need(custodian_spki!=self.genesis['signer_spki'],'CUSTODIAN_ALIAS')
        hexbytes(self.genesis['policy_sha256'],32);p256(self.genesis['signer_spki'])
        need(set(self.pins)==ROLES and sha(canonical(self.pins))==self.genesis['role_registry_sha256'] and len(set(self.pins.values()))==len(ROLES),'GENESIS_ROLE_PIN')
        for pin in self.pins.values():hexbytes(pin,32)
        prev=legacy_genesis;seen=set()
        for i,raw in enumerate(self.legacy,1):
            if native_legacy is not None:
                prev=native_legacy(raw,i,prev,seen);continue
            r=parse(raw);need(type(r) is dict and set(r)=={'profile','operation','signature','counter_after'} and r['profile']==LEGACY,'LEGACY_RECEIPT_SCHEMA');rid=r['operation']['request_id'];need(type(rid) is str and re.fullmatch(r'req-[0-9a-f]{32}',rid) and rid not in seen,'LEGACY_REQUEST_ID');seen.add(rid)
            prev=verify_receipt(raw,[(1,len(self.legacy),1,self.genesis['signer_spki'])],expected_generation=i,expected_previous=prev,expected_identity=identity)['head']
        need(prev==self.genesis['head'],'LEGACY_HEAD')
        self.anchor=sha(canonical(dict(genesis=self.genesis,identity=identity,legacy_manifest=legacy_manifest_sha256,custodian_spki=custodian_spki)))
    @contextmanager
    def lock(self):
        import fcntl  # Only the POSIX writer needs an OS file lock.
        # Same separate lock naming/framing as v3; only one writer protocol may
        # own this explicitly provisioned journal path.
        with self.path.with_suffix('.lock').open('a+b') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            try:yield
            finally:fcntl.flock(f,fcntl.LOCK_UN)
    verify_commit = staticmethod(validate_new_receipt)

    def _apply(self,state,event,now):
        floor=state['floor'];pending=state['pending']
        need(type(event) is dict and set(event)=={'type','data'},'EVENT_SCHEMA');typ=event['type'];data=event['data']
        if typ==ROTATE:
            need(pending is None,'HOLD_UNCERTAIN_OPERATION')
            c=verify(canonical(data),floor,self.pins,now);nonce=data['transition']['nonce']
            need(nonce not in state['nonces'],'NONCE_REUSE_DIFFERENT_REQUEST')
            need(c['next_floor']['signer_spki']!=self.custodian_spki,'CUSTODIAN_ALIAS')
            state['floor']=c['next_floor'];state['nonces'].add(nonce)
        elif typ==RESERVE:
            need(pending is None,'HOLD_UNCERTAIN_OPERATION')
            s=validate_operation(data,floor,self.pins,self.identity,now);nonce=s['nonce']
            need(nonce not in state['nonces'],'NONCE_REUSE_DIFFERENT_REQUEST')
            state['nonces'].add(nonce);state['pending']=data
        elif typ==COMPLETE:
            need(pending is not None,'NO_RESERVATION')
            # Do not re-check expiry after a possibly executed signing effect;
            # its original reservation was validated against the same floor.
            self.verify_commit(data,pending,floor)
            state['floor']=dict(floor,generation=pending['statement']['generation'],head=sha(canonical(data)))
            state['pending']=None
        else:raise Rejected('EVENT_TYPE')
    def _load(self):
        with self.path.open('rb') as f:raw=f.read(MAX_JOURNAL+1)
        need(len(raw)<=MAX_JOURNAL and (not raw or raw.endswith(b'\n')),'JOURNAL_SIZE_OR_TRUNCATED')
        state=dict(floor=copy.deepcopy(self.genesis),pending=None,nonces=set());prev=ZERO;records=[]
        for i,line in enumerate(raw.splitlines(),1):
            try:r=json.loads(line)
            except (ValueError,UnicodeError) as e:raise Rejected('JOURNAL_JSON') from e
            need(canonical(r)==line and type(r) is dict and set(r)=={'body','signature'},'JOURNAL_RECORD')
            b=r['body'];need(type(b) is dict and set(b)=={'profile','anchor','sequence','previous_record','event','committed_at','authority'} and b['profile']==PROFILE and b['anchor']==self.anchor and type(b['sequence']) is int and b['sequence']==i and b['previous_record']==prev and b['authority']=='NONE' and uint(b['committed_at']),'JOURNAL_CHAIN')
            try:verify_p256(self.public,r['signature'],journal_bytes(b))
            except InvalidSignature as e:raise Rejected('CUSTODIAN_SIGNATURE') from e
            self._apply(state,b['event'],b['committed_at']);prev=sha(journal_bytes(r));records.append(r)
        return state,prev,records,raw
    def read(self):
        with self.lock():return self._load()[:3]
    def _append(self,loaded,event,key,now):
        state,prev,records,raw=loaded
        need(spki(key)==self.custodian_spki and uint(now),'CUSTODIAN_PIN_OR_CLOCK')
        self._apply(state,event,now)
        b=dict(profile=PROFILE,anchor=self.anchor,sequence=len(records)+1,previous_record=prev,event=event,committed_at=now,authority='NONE')
        r=dict(body=b,signature=sign_receipt(key,b));data=journal_bytes(r)
        durable_replace(self.path,raw+data)
        return data
    def rotate(self,bundle,custodian,now,*,crash_after_commit=False):
        bundle=parse(canonical(bundle));need(type(bundle) is dict and type(bundle.get('transition')) is dict,'ROTATION_SCHEMA');nonce=bundle['transition'].get('nonce');hexbytes(nonce,32)
        need(spki(custodian)==self.custodian_spki,'CUSTODIAN_PIN')
        with self.lock():
            loaded=self._load()
            for r in loaded[2]:
                e=r['body']['event']
                if e['type']==ROTATE and e['data']['transition']['nonce']==nonce:
                    need(canonical(e['data'])==canonical(bundle),'NONCE_REUSE_DIFFERENT_REQUEST');sync_retained(self.path);return journal_bytes(r),True
            data=self._append(loaded,dict(type=ROTATE,data=bundle),custodian,now)
            if crash_after_commit:os._exit(99)
            return data,False
    def operate(self,bundle,custodian,signer,now,*,crash=None,sign_callback=receipt_sign):
        """The callback is synthetic, invoked only under lock after reservation.
        A pending reservation is never automatically signed again or discarded.
        Existing historical receipts are returned without a signer callback.
        """
        bundle=parse(canonical(bundle));need(type(bundle) is dict and type(bundle.get('statement')) is dict,'OP_BUNDLE');nonce=bundle['statement'].get('nonce');hexbytes(nonce,32)
        need(bundle['statement'].get('profile') not in (PLANNER_OP, DECISION_OP), 'NATIVE_ENTRYPOINT_REQUIRED')
        need(spki(custodian)==self.custodian_spki,'CUSTODIAN_PIN')
        with self.lock():
            loaded=self._load();state=loaded[0];original=None
            for r in loaded[2]:
                e=r['body']['event']
                if e['type']==RESERVE and e['data']['statement']['nonce']==nonce:
                    need(canonical(e['data'])==canonical(bundle),'NONCE_REUSE_DIFFERENT_REQUEST');original=e['data']
                elif e['type']==COMPLETE and e['data']['statement']['nonce']==nonce:
                    need(original is not None,'MISSING_RESERVATION');sync_retained(self.path);return canonical(e['data']),True
            need(state['pending'] is None,'HOLD_UNCERTAIN_OPERATION')
            floor=copy.deepcopy(state['floor'])
            validate_operation(bundle,floor,self.pins,self.identity,now)
            need(spki(signer)==floor['signer_spki'],'RETIRED_OR_WRONG_SIGNER')
            self._append(loaded,dict(type=RESERVE,data=bundle),custodian,now)
            if crash=='after_reserve':os._exit(91)
            body=receipt_body(bundle,floor);receipt=dict(body,signature=sign_callback(signer,body))
            if crash=='after_sign':os._exit(92)
            self._append(self._load(),dict(type=COMPLETE,data=receipt),custodian,now)
            if crash=='after_commit':os._exit(93)
            return canonical(receipt),False
