"""Research-only public verifier for a receipt-signer epoch transition.
Not a signer, governance decision, attestation, latest-floor provider or runtime.
Synthetic fixtures only. Caller must supply an independently verified exact floor.
"""
import hashlib
import json
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.hazmat.primitives import hashes, serialization

PROFILE = 'ARIO-R22.30-EPOCH-TRANSITION-TEST-v2'
ROLES = {'SEPEHR_GOVERNANCE', 'ARIO_GOVERNANCE', 'LAPTOP', 'USB', 'HDD', 'CLOUD'}
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
FIELDS = {'profile','scope','authority','epoch','next_epoch','generation','head','old_spki','new_spki','policy_sha256','nonce','issued_at','expires_at','prior_transition','floor_sha256'}
FLOOR_FIELDS = {'epoch','generation','head','signer_spki','policy_sha256','prior_transition','role_registry_sha256','retired_spki_sha256'}

class Rejected(ValueError): pass

def need(ok, why):
    if not ok: raise Rejected(why)

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')

def sha(x): return hashlib.sha256(x).hexdigest()

def hexbytes(s, n):
    need(type(s) is str and re.fullmatch('[0-9a-f]{%d}'%(2*n),s) is not None,'HEX')
    return bytes.fromhex(s)

def uint(x): return type(x) is int and 0<=x<=2**53-1

def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=16384,'SIZE')
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,'DUPLICATE');d[k]=v
        return d
    def bad(_): raise Rejected('NONFINITE')
    try:
        obj=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)
        need(canonical(obj)==raw,'NONCANONICAL');return obj
    except (UnicodeError,ValueError,TypeError,RecursionError) as e: raise Rejected(str(e)) from e

def p256(s):
    raw=hexbytes(s,91)
    try: key=serialization.load_der_public_key(raw)
    except ValueError as e: raise Rejected('SPKI') from e
    need(isinstance(key,ec.EllipticCurvePublicKey) and isinstance(key.curve,ec.SECP256R1) and key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)==raw,'SPKI')
    return key

def message(kind, role, decision, t):
    return canonical({'domain':PROFILE,'kind':kind,'role':role,'decision':decision,'transition_sha256':sha(canonical(t))})

def transition_id(t):
    # Stable identity of the signed statement, not randomized proof bytes.
    return sha(canonical({'domain':PROFILE,'kind':'transition_identity','transition':t}))

def verify_p256(key,sig,msg):
    b=hexbytes(sig,64);r,s=int.from_bytes(b[:32],'big'),int.from_bytes(b[32:],'big')
    need(0<r<N and 0<s<=N//2,'SCALAR')
    key.verify(utils.encode_dss_signature(r,s),msg,ec.ECDSA(hashes.SHA256()))

def validate_floor(floor):
    """Validate the complete floor structure before relying on any of its pins."""
    need(type(floor) is dict and set(floor)==FLOOR_FIELDS,'FLOOR_REQUIRED')
    need(uint(floor['epoch']) and floor['epoch']>=1 and uint(floor['generation']),'FLOOR_RANGE')
    for f in ('head','policy_sha256','prior_transition','role_registry_sha256'):hexbytes(floor[f],32)
    retired=floor['retired_spki_sha256']
    need(type(retired) is list and len(retired)<=1024,'RETIRED_HISTORY_BOUND')
    for item in retired: hexbytes(item,32)
    need(retired==sorted(set(retired)),'RETIRED_HISTORY_CANONICAL')
    p256(floor['signer_spki'])
    need(sha(bytes.fromhex(floor['signer_spki'])) not in retired,'CURRENT_KEY_RETIRED_OR_MALFORMED')


def authorized_transition(raw, floor, role_pins, now):
    """No state writes; result is candidate only. Never infer latest from input."""
    validate_floor(floor)
    retired = floor['retired_spki_sha256']
    need(type(role_pins) is dict and set(role_pins)==ROLES,'ROLE_PINS')
    pins={r:hexbytes(k,32) for r,k in role_pins.items()}
    need(len(set(pins.values()))==len(ROLES),'ROLE_ALIAS')
    need(sha(canonical(role_pins))==floor['role_registry_sha256'],'ROLE_REGISTRY_PIN')
    bundle=parse(raw)
    need(type(bundle) is dict and set(bundle)=={'transition','proofs','old_receipt_proof','new_possession_proof'},'BUNDLE')
    t=bundle['transition'];need(type(t) is dict and set(t)==FIELDS,'TRANSITION')
    need(t['profile']==PROFILE and t['scope']=='TEST_ONLY' and t['authority']=='NONE','SCOPE')
    need(all(uint(t[k]) for k in ('epoch','next_epoch','generation','issued_at','expires_at')) and uint(now),'INTEGER')
    need(t['epoch']==floor['epoch'] and t['next_epoch']==t['epoch']+1 and t['generation']==floor['generation'],'EPOCH_OR_GENERATION')
    need(t['head']==floor['head'] and t['old_spki']==floor['signer_spki'] and t['policy_sha256']==floor['policy_sha256'] and t['prior_transition']==floor['prior_transition'],'STALE_OR_FORKED_FLOOR')
    need(t['floor_sha256']==sha(canonical(floor)),'FLOOR_BINDING')
    hexbytes(t['nonce'],32)
    need(t['issued_at']<=now<t['expires_at'] and 0<t['expires_at']-t['issued_at']<=900,'FRESHNESS')
    need(t['new_spki']!=t['old_spki'],'SAME_KEY');new=p256(t['new_spki'])
    need(sha(bytes.fromhex(t['new_spki'])) not in retired,'RETIRED_KEY_REUSE')
    need(len(retired)<1024,'RETIRED_HISTORY_LIMIT')
    proofs=bundle['proofs'];need(type(proofs) is list and len(proofs)==len(ROLES),'PROOF_COUNT')
    seen=set()
    try:
        for p in proofs:
            need(type(p) is dict and set(p)=={'role','decision','signature'},'PROOF')
            role=p['role'];need(type(role) is str and role in pins and role not in seen,'PROOF_ROLE')
            decision='APPROVE' if role.endswith('_GOVERNANCE') else 'PRESENT'
            need(p['decision']==decision,'VETO_OR_MISSING_CONSENT')
            Ed25519PublicKey.from_public_bytes(pins[role]).verify(hexbytes(p['signature'],64),message('authorization',role,decision,t));seen.add(role)
        need(seen==ROLES,'ROLES')
        need([p['role'] for p in proofs]==sorted(ROLES),'PROOF_ORDER')
    except InvalidSignature as e: raise Rejected('INVALID_SIGNATURE') from e
    return bundle

def verify(raw, floor, role_pins, now):
    bundle=authorized_transition(raw, floor, role_pins, now)
    t=bundle['transition']
    old,new=p256(t['old_spki']),p256(t['new_spki'])
    retired=floor['retired_spki_sha256']
    try:
        verify_p256(old,bundle['old_receipt_proof'],message('retirement_binding','OLD_RECEIPT_KEY','BIND',t))
        verify_p256(new,bundle['new_possession_proof'],message('possession','NEW_RECEIPT_KEY','BIND',t))
    except InvalidSignature as e: raise Rejected('INVALID_SIGNATURE') from e
    # Keep previous operation head intact; chain the separate transition record.
    return {'status':'VERIFIED_TRANSITION_CANDIDATE_TEST_ONLY','authority':'NONE','latest':'NOT_ESTABLISHED_BY_VERIFIER',
            'next_floor':{'epoch':t['next_epoch'],'generation':t['generation'],'head':t['head'],'signer_spki':t['new_spki'],'policy_sha256':t['policy_sha256'],'prior_transition':transition_id(t),'role_registry_sha256':floor['role_registry_sha256'],'retired_spki_sha256':sorted(retired+[sha(bytes.fromhex(t['old_spki']))])},
            'retired_spki':t['old_spki']}
