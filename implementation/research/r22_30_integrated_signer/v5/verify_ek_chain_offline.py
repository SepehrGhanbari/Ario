"""Offline TEST_ONLY verifier for the exact Infineon RSA CA 003 EK profile.
Pins originate from official manufacturer HTTPS retrieval, not the EK certificate.
Not a general PKIX engine; does not establish AIK trust or authorize signing.
"""
import hashlib, datetime
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
ROOT_PIN='899e35474c9807eb4c7f2f7a12da0028fb250cd02154d0009fca7d9c66574f3b'
CA_PIN='5bd8f015e92dd368384efd0352cf5b3bb8a0f42db3a017392dee45926b9d0750'
HASHES={'sha256','sha384','sha512'}
def need(x,reason):
    if not x: raise ValueError(reason)
def cert(raw):
    need(0<len(raw)<=65536,'CERT_SIZE')
    return x509.load_pem_x509_certificate(raw) if raw.startswith(b'-----') else x509.load_der_x509_certificate(raw)
def digest(c):return hashlib.sha256(c.public_bytes(serialization.Encoding.DER)).hexdigest()
def ext(c,t):return c.extensions.get_extension_for_class(t).value
def signed(child,parent,body):
    need(child.issuer==parent.subject,'ISSUER')
    need(child.signature_hash_algorithm.name in HASHES,'HASH')
    key=parent.public_key();need(isinstance(key,rsa.RSAPublicKey) and key.key_size>=2048,'RSA')
    key.verify(child.signature,body,padding.PKCS1v15(),child.signature_hash_algorithm)
def verify(leaf_raw,ca_raw,root_raw,leaf_crl_raw,ca_crl_raw,ek_spki,now):
    need(now.tzinfo is not None,'UTC_TIME_REQUIRED')
    leaf,ca,root=map(cert,(leaf_raw,ca_raw,root_raw))
    need(digest(root)==ROOT_PIN and digest(ca)==CA_PIN,'CA_PIN')
    need(leaf.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)==ek_spki,'EK_PUBLIC_MISMATCH')
    for c in (leaf,ca,root):
        need(c.not_valid_before_utc<=now<=c.not_valid_after_utc,'VALIDITY')
        need(all(not e.critical or isinstance(e.value,(x509.BasicConstraints,x509.KeyUsage,x509.SubjectAlternativeName)) for e in c.extensions),'UNKNOWN_CRITICAL_EXTENSION')
    need(not ext(leaf,x509.BasicConstraints).ca and ext(leaf,x509.KeyUsage).key_encipherment and not ext(leaf,x509.KeyUsage).key_cert_sign,'EK_USAGE')
    need(x509.ObjectIdentifier('2.23.133.8.1') in ext(leaf,x509.ExtendedKeyUsage),'EK_EKU')
    need(isinstance(leaf.public_key(),rsa.RSAPublicKey) and leaf.public_key().key_size>=2048,'EK_RSA')
    need(ext(ca,x509.BasicConstraints).ca and ext(ca,x509.BasicConstraints).path_length==0 and ext(root,x509.BasicConstraints).ca,'CA_CONSTRAINT')
    need(ext(root,x509.BasicConstraints).path_length is None or ext(root,x509.BasicConstraints).path_length>=1,'ROOT_PATH')
    for c in (ca,root):
        usage=ext(c,x509.KeyUsage);need(usage.key_cert_sign and usage.crl_sign,'CA_USAGE')
    for child,parent in ((leaf,ca),(ca,root),(root,root)):
        signed(child,parent,child.tbs_certificate_bytes)
    for raw,child,parent in ((leaf_crl_raw,leaf,ca),(ca_crl_raw,ca,root)):
        need(0<len(raw)<=8*1024*1024,'CRL_SIZE')
        crl=x509.load_pem_x509_crl(raw) if raw.startswith(b'-----') else x509.load_der_x509_crl(raw)
        need(all(e.oid in (x509.ExtensionOID.AUTHORITY_KEY_IDENTIFIER,x509.ExtensionOID.CRL_NUMBER) for e in crl.extensions),'CRL_PROFILE')
        signed(crl,parent,crl.tbs_certlist_bytes)
        need(crl.next_update_utc is not None and crl.last_update_utc<=now<=crl.next_update_utc,'CRL_FRESHNESS')
        need(crl.get_revoked_certificate_by_serial_number(child.serial_number) is None,'REVOKED')
    return dict(status='EK_CHAIN_AND_CRL_VERIFIED_TEST_ONLY',scope='TEST_ONLY',authority='NONE',aik_trust='NOT_ESTABLISHED',signer_attestation='NOT_ESTABLISHED',root_sha256=ROOT_PIN,intermediate_sha256=CA_PIN)
