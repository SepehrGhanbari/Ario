"""Offline, bounded TPM2_CertifyCreation verifier. No TPM or network.
Self-attestation proves ticket acceptance in the observed lab path, not external EK trust.
"""
import hashlib,struct
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,utils
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).digest()
class R:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):
        need(0<=n<=len(self.b)-self.i,'BOUND');v=self.b[self.i:self.i+n];self.i+=n;return v
    def u16(self):return int.from_bytes(self.take(2),'big')
    def u32(self):return int.from_bytes(self.take(4),'big')
    def b2(self):return self.take(self.u16())
    def end(self):need(self.i==len(self.b),'TRAILING')
def verify(raw,expected_response_sha256,public,expected_spki_sha256,creation_data,creation_hash,nonce,qualified_name):
    need(type(raw) is bytes and 0<len(raw)<=16384 and sha(raw).hex()==expected_response_sha256,'RESPONSE_PIN')
    need(len(nonce)==32 and len(creation_hash)==32 and sha(creation_data)==creation_hash,'CREATION_HASH')
    need(len(qualified_name)==34 and qualified_name[:2]==b'\x00\x0b','QUALIFIED_NAME')
    r=R(public)
    need(r.u16()==0x23 and r.u16()==0x0b and r.u32()==0x50472 and r.b2()==b'','PUBLIC_PROFILE')
    need([r.u16() for _ in range(5)]==[0x10,0x18,0x0b,3,0x10],'SIGN_SCHEME')
    x,y=r.b2(),r.b2();r.end();need(len(x)==len(y)==32,'COORDINATES')
    key=ec.EllipticCurvePublicNumbers(int.from_bytes(x,'big'),int.from_bytes(y,'big'),ec.SECP256R1()).public_key()
    der=key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    need(sha(der).hex()==expected_spki_sha256,'AIK_PIN')
    name=b'\x00\x0b'+sha(public)
    r=R(raw);q=R(r.take(r.u32()))
    att=q.b2()
    need(q.u16()==0x18 and q.u16()==0x0b,'SIGNATURE_SCHEME')
    sr,ss=q.b2(),q.b2();q.end()
    need(1<=len(sr)<=32 and 1<=len(ss)<=32,'SIGNATURE_SIZE')
    need(r.b2()==b'' and r.take(1) in (b'\0',b'\x01') and r.b2()==b'','AUTH_FRAME');r.end()
    key.verify(utils.encode_dss_signature(int.from_bytes(sr,'big'),int.from_bytes(ss,'big')),att,ec.ECDSA(hashes.SHA256()))
    a=R(att);need(a.u32()==0xff544347 and a.u16()==0x801a,'ATTEST_CREATION')
    need(a.b2()==qualified_name,'SIGNER_QUALIFIED_NAME')
    need(a.b2()==nonce,'FRESH_NONCE')
    a.take(16);safe=a.take(1);need(safe in (b'\0',b'\x01'),'CLOCK_SAFE_FLAG');a.take(8)
    need(a.b2()==name,'OBJECT_NAME')
    need(a.b2()==creation_hash,'ATTESTED_CREATION_HASH');a.end()
    return dict(status='CERTIFY_CREATION_SIGNATURE_AND_BINDINGS_VERIFIED_TEST_ONLY',scope='TEST_ONLY',authority='NONE',aik_trust='NOT_ESTABLISHED',credential_activation='NOT_ESTABLISHED',signer='SELF_ATTESTING_LAB_AIK',response_sha256=expected_response_sha256,public_spki_sha256=expected_spki_sha256,creation_hash_sha256=creation_hash.hex(),key_use='NOT_AUTHORIZED')
