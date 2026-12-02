"""Read-only R22.30 bridge preflight, NOT native signer or journal authority.
The existing Go executable verifies three signed reservation chains. No calls
 to reserve, sign, TPM or journal mutation are made by this adapter.
Inputs (binary/pins and exact history) require an authenticated external floor.
"""
from pathlib import Path
import subprocess
from epoch_transition import canonical, sha, hexbytes, need, transition_id, p256

DOMAIN = 'ARIO-R22.30-TYPED-WITNESS-EVENT-TEST-v1'
MAX_PROOFS = 2 << 20


def typed_root(kind, statement, *, scope_pin):
    """Stable event identity, independent of proof/signature ordering.
    This is a proposed NEW witness event domain, not the existing operation root.
    Existing witness roots must stay unchanged; migration needs an explicit pin.
    """
    hexbytes(scope_pin,32)
    need(kind in ('OPERATION','RECEIPT_SIGNER_ROTATION'),'EVENT_KIND')
    need(type(statement) is dict,'EVENT_STATEMENT')
    digest = transition_id(statement) if kind == 'RECEIPT_SIGNER_ROTATION' else sha(canonical(statement))
    return sha(canonical(dict(domain=DOMAIN, scope_pin=scope_pin,kind=kind,statement_sha256=digest)))


def check_key_binding(expected, observed_name, observed_spki):
    """Check independently provisioned Name + public DER pins, not attestation."""
    need(type(expected) is dict and set(expected)=={'tpm_name','spki_sha256'},'KEY_PIN')
    raw_name=hexbytes(expected['tpm_name'],34)
    need(raw_name[:2]==b'\x00\x0b','TPM_NAME_ALGORITHM')
    hexbytes(expected['spki_sha256'],32)
    p256(observed_spki)
    need(observed_name==expected['tpm_name'] and sha(bytes.fromhex(observed_spki))==expected['spki_sha256'],'KEY_BINDING')


def verify_existing_bridge(binary, pins, roots, nonce, proofs, *, binary_sha256, pins_sha256, run=subprocess.run):
    """Call exact existing bridge verify/verify-next ABI; no fake witness result.
    For >1 roots requires ChainProof shape; caller provides actual proofs.
    Does not establish latest, authority, or authorization to perform a signature.
    """
    binary=Path(binary).resolve(strict=True);pins=Path(pins).resolve(strict=True)
    for pin in (binary_sha256,pins_sha256,nonce):hexbytes(pin,32)
    need(sha(binary.read_bytes())==binary_sha256 and sha(pins.read_bytes())==pins_sha256,'BRIDGE_PIN')
    need(type(roots) is list and 1<=len(roots)<=64,'WITNESS_HISTORY_BOUND')
    for root in roots:hexbytes(root,32)
    need(type(proofs) is list and len(proofs)==3,'THREE_RESERVATIONS')
    raw=canonical(proofs);need(len(raw)<=MAX_PROOFS,'PROOF_SIZE')
    if len(roots)==1:
        argv=[str(binary),'verify',str(pins),nonce,roots[0]]
        marker=b'RESERVATIONS_VERIFIED_TEST_ONLY'
    else:
        argv=[str(binary),'verify-next',str(pins),nonce,canonical(roots).decode('ascii')]
        marker=b'RESERVATION_CHAIN_VERIFIED_TEST_ONLY'
    result=run(argv,input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
    need(result.returncode==0 and result.stdout.strip()==marker,'WITNESS_VERIFY_REJECTED')
    return {'result':'EXISTING_BRIDGE_VERIFIER_ACCEPTED_TEST_ONLY','witness_sequence':len(roots),'root':roots[-1],'authority':'NONE','latest':'NOT_ESTABLISHED'}
