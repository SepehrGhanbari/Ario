"""Independent P-256 raw-signature / EIP-7951 input-format oracle.

This verifies Python/OpenSSL signature semantics and byte layout. It does NOT
execute the EVM precompile or prove that the contract is deployed on Sepolia.
"""
import hashlib
import unittest

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.exceptions import InvalidSignature

CURVE_N = int("ffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551", 16)
HALF_N = CURVE_N // 2


def word(value: int) -> bytes:
    return value.to_bytes(32, "big")


def p256verify_input(digest: bytes, r: int, s: int, qx: int, qy: int) -> bytes:
    if len(digest) != 32:
        raise ValueError("digest must be exactly 32 bytes")
    return digest + word(r) + word(s) + word(qx) + word(qy)


class P256EncodingTests(unittest.TestCase):
    def test_raw_cng_shape_matches_eip7951_160_byte_input(self):
        private_key = ec.generate_private_key(ec.SECP256R1())
        public_numbers = private_key.public_key().public_numbers()
        digest = hashlib.sha256(b"Ario R63 synthetic exact approval request").digest()

        der_signature = private_key.sign(digest, ec.ECDSA(utils.Prehashed(hashes.SHA256())))
        r, s = utils.decode_dss_signature(der_signature)
        if s > HALF_N:
            s = CURVE_N - s
        raw_signature = word(r) + word(s)
        encoded = p256verify_input(digest, r, s, public_numbers.x, public_numbers.y)

        self.assertEqual(len(raw_signature), 64)
        self.assertEqual(len(encoded), 160)
        self.assertEqual(encoded[:32], digest)
        self.assertEqual(encoded[32:64], word(r))
        self.assertEqual(encoded[64:96], word(s))
        self.assertEqual(encoded[96:128], word(public_numbers.x))
        self.assertEqual(encoded[128:160], word(public_numbers.y))
        self.assertLessEqual(s, HALF_N)

        # Parse the exact 160-byte EIP input and independently verify its signature.
        parsed_digest = encoded[:32]
        parsed_r = int.from_bytes(encoded[32:64], "big")
        parsed_s = int.from_bytes(encoded[64:96], "big")
        parsed_x = int.from_bytes(encoded[96:128], "big")
        parsed_y = int.from_bytes(encoded[128:160], "big")
        self.assertEqual((parsed_x, parsed_y), (public_numbers.x, public_numbers.y))
        parsed_der = utils.encode_dss_signature(parsed_r, parsed_s)
        verifier = ec.ECDSA(utils.Prehashed(hashes.SHA256()))
        private_key.public_key().verify(parsed_der, parsed_digest, verifier)

        changed_digest = hashlib.sha256(b"different exact approval request").digest()
        with self.assertRaises(InvalidSignature):
            private_key.public_key().verify(parsed_der, changed_digest, verifier)

        other_key = ec.generate_private_key(ec.SECP256R1())
        with self.assertRaises(InvalidSignature):
            other_key.public_key().verify(parsed_der, parsed_digest, verifier)

    def test_high_s_variant_exceeds_low_s_canonical_limit(self):
        private_key = ec.generate_private_key(ec.SECP256R1())
        digest = hashlib.sha256(b"Ario R63 high-S rejection fixture").digest()
        der_signature = private_key.sign(digest, ec.ECDSA(utils.Prehashed(hashes.SHA256())))
        r, s = utils.decode_dss_signature(der_signature)
        low_s = min(s, CURVE_N - s)
        high_s = CURVE_N - low_s
        self.assertGreater(high_s, HALF_N)
        self.assertLessEqual(low_s, HALF_N)
        # EIP-7951 itself accepts ECDSA's mathematically equivalent high-S form;
        # the Ario registry applies the stricter low-S canonical form.


if __name__ == "__main__":
    unittest.main(verbosity=2)
