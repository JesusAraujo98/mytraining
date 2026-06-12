import unittest

import pyotp
from cryptography.fernet import Fernet

from app import security


class TestTotp(unittest.TestCase):
    def setUp(self):
        self.encryption_key = Fernet.generate_key().decode()
        self.secret = security.generate_totp_secret()

    def test_encrypt_decrypt_roundtrip(self):
        enc = security.encrypt_totp_secret(
            self.secret, encryption_key=self.encryption_key
        )
        self.assertNotIn(self.secret, enc)
        dec = security.decrypt_totp_secret(enc, encryption_key=self.encryption_key)
        self.assertEqual(dec, self.secret)

    def test_wrong_key_cannot_decrypt(self):
        enc = security.encrypt_totp_secret(
            self.secret, encryption_key=self.encryption_key
        )
        other_key = Fernet.generate_key().decode()
        with self.assertRaises(Exception):
            security.decrypt_totp_secret(enc, encryption_key=other_key)

    def test_valid_code_accepted(self):
        code = pyotp.TOTP(self.secret).now()
        self.assertTrue(security.verify_totp(self.secret, code))

    def test_garbage_code_rejected(self):
        self.assertFalse(security.verify_totp(self.secret, "000001"))

    def test_provisioning_uri_contains_issuer(self):
        uri = security.totp_provisioning_uri(self.secret, email="ana@example.com")
        self.assertIn("otpauth://totp/", uri)
        self.assertIn("Pil%C3%B3n", uri)


if __name__ == "__main__":
    unittest.main()
