"""Read-only public verifier for bounded P-256/SHA256 KAWA Certify evidence.
It deliberately cannot assert AIK/EK trust or authorize production.
"""
import hashlib,json,struct
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,utils
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).digest()
def bhex(s,n=None):
    need(type(s) is str and len(s)%2==0,'HEX');b=bytes.fromhex(s)
    need(b.hex()==s and (n is None or len(b)==n),'HEX');return b
class Reader:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):
        need(0<=n<=len(self.b)-self.i,'BOUND');v=self.b[self.i:self.i+n];self.i+=n;return v
    def u16(self):return int.from_bytes(self.take(2),'big')
    def u32(self):return int.from_bytes(self.take(4),'big')
    def b2(self):return self.take(self.u16())
    def end(self):need(self.i==len(self.b),'TRAILING')
def verify(raw,expected_sha256,nonce_hex,aik_sha256,subject_blob_sha256):
    need(0<len(raw)<=65536 and sha(raw).hex()==expected_sha256,'CAPTURE_PIN')
    d=json.loads(raw)
    need(json.dumps(d,sort_keys=True,separators=(',',':')).encode('ascii')==raw,'CANONICAL')
    need(set(d)=={'profile','scope','authority','challenge','aik_spki','subject_ecc_public','claim','aik_trust'},'SCHEMA')
    need(d['profile']=='ARIO-TPM-SHA256-CERTIFY-TEST-v1' and d['scope']=='TEST_ONLY' and d['authority']=='NONE' and d['aik_trust']=='NOT_ESTABLISHED','LIMITS')
    nonce=bhex(nonce_hex,32);need(d['challenge']==nonce_hex,'NONCE_PIN')
    der=bhex(d['aik_spki']);need(sha(der).hex()==aik_sha256,'AIK_PIN')
    key=serialization.load_der_public_key(der)
    need(isinstance(key,ec.EllipticCurvePublicKey) and isinstance(key.curve,ec.SECP256R1),'AIK_TYPE')
    need(key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)==der,'AIK_DER')
    b=bhex(d['claim']);need(len(b)>=24,'HEADER')
    magic,version,header,natt,nsig,npub=struct.unpack_from('<6I',b)
    need((magic,version,header,nsig)==(0x4b415741,1,24,64) and len(b)==header+natt+nsig+npub and natt>0 and npub>0,'KAWA')
    att=b[24:24+natt];sig=b[24+natt:24+natt+nsig];pub=b[-npub:]
    key.verify(utils.encode_dss_signature(int.from_bytes(sig[:32],'big'),int.from_bytes(sig[32:],'big')),att,ec.ECDSA(hashes.SHA256()))
    ar=Reader(att);need(ar.u32()==0xff544347 and ar.u16()==0x8017,'TPM_CERTIFY')
    ar.b2();need(ar.b2()==nonce,'CERTIFY_NONCE');ar.take(17);ar.take(8)
    name=ar.b2();ar.b2();ar.end();need(name==b'\x00\x0b'+sha(pub),'TPM_NAME')
    r=Reader(pub);need(r.u16()==0x23 and r.u16()==0x0b,'TPM_PUBLIC_TYPE')
    attrs=r.u32();need(attrs&0x40032==0x40032 and not attrs&0x30000,'SUBJECT_ATTRIBUTES')
    r.b2();need(r.u16()==0x10,'SYMMETRIC');scheme=r.u16()
    if scheme==0x18:need(r.u16()==0x0b,'SUBJECT_HASH')
    else:need(scheme==0x10,'SUBJECT_SCHEME')
    need(r.u16()==3 and r.u16()==0x10,'CURVE_KDF')
    x,y=r.b2(),r.b2();r.end();need(len(x)==len(y)==32,'COORDINATES')
    sp=bhex(d['subject_ecc_public'],72)
    need(sha(sp).hex()==subject_blob_sha256,'SUBJECT_PIN')
    need(struct.unpack_from('<2I',sp)==(0x31534345,32) and sp[8:]==x+y,'SUBJECT_BINDING')
    sk=ec.EllipticCurvePublicNumbers(int.from_bytes(x,'big'),int.from_bytes(y,'big'),ec.SECP256R1()).public_key()
    subject_der=sk.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    return dict(status='SHA256_CERTIFY_SIGNATURE_NONCE_SUBJECT_VERIFIED_TEST_ONLY',scope='TEST_ONLY',authority='NONE',aik_trust='NOT_ESTABLISHED',credential_activation='NOT_ESTABLISHED',claim_sha256=expected_sha256,aik_spki_sha256=aik_sha256,subject_spki_sha256=sha(subject_der).hex())
