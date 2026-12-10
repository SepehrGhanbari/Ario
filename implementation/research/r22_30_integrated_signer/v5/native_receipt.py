"""Offline verifier for an existing bounded native receipt."""
import re
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils
import epoch_transition as epoch
from epoch_transition import canonical, need
import unified_journal as v5


def native_scalars(signature):
    need(isinstance(signature, str) and re.fullmatch(r"(?:[0-9a-f]{2}){10,72}", signature), "NATIVE_ENCODING")
    data = bytes.fromhex(signature)
    need(data[:4] == bytes.fromhex("0018000b"), "TPMT_SIGNATURE")
    offset = 4
    scalars = []
    for _ in range(2):
        size = int.from_bytes(data[offset:offset+2], "big")
        offset += 2
        need(1 <= size <= 32 and offset + size <= len(data), "TPMT_SCALAR_LENGTH")
        value = int.from_bytes(data[offset:offset+size], "big")
        need(0 < value < epoch.N, "TPMT_SCALAR")
        scalars.append(value)
        offset += size
    need(offset == len(data), "TPMT_TRAILING")
    return scalars


def transition_proof(signature):
    r, s = native_scalars(signature)
    return (r.to_bytes(32, "big") + min(s, epoch.N-s).to_bytes(32, "big")).hex()


def native_verify(spki, signature, message):
    epoch.p256(spki).verify(utils.encode_dss_signature(*native_scalars(signature)), message, ec.ECDSA(hashes.SHA256()))


def verify_native_receipt(receipt, bundle, floor):
    body = v5.receipt_body(bundle, floor)
    need(set(receipt) == set(body) | {"signature"} and canonical(dict(body, signature=receipt["signature"])) ==
         canonical(receipt), "NATIVE_RECEIPT_BINDING")
    native_verify(floor["signer_spki"], receipt["signature"], canonical(body))
