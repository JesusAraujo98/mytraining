"""Unit tests de las primitivas de seguridad — sin DB, sin Redis."""

import unittest

import jwt as pyjwt

from app import security

SECRET = "test-secret-no-usar-en-prod"
ISSUER = "pilon-auth"


class TestPasswords(unittest.TestCase):
    def test_hash_and_verify(self):
        h = security.hash_password("correct horse battery staple")
        self.assertTrue(security.verify_password("correct horse battery staple", h))

    def test_wrong_password_fails(self):
        h = security.hash_password("password-real")
        self.assertFalse(security.verify_password("password-otro", h))

    def test_hash_is_not_plaintext(self):
        h = security.hash_password("secreto123456")
        self.assertNotIn("secreto123456", h)


class TestAccessTokens(unittest.TestCase):
    def _make(self, ttl=900):
        return security.create_access_token(
            user_id="user-1",
            session_id="sess-1",
            secret=SECRET,
            issuer=ISSUER,
            ttl_seconds=ttl,
        )

    def test_roundtrip(self):
        payload = security.decode_access_token(
            self._make(), secret=SECRET, issuer=ISSUER
        )
        self.assertEqual(payload["sub"], "user-1")
        self.assertEqual(payload["sid"], "sess-1")

    def test_expired_token_rejected(self):
        token = self._make(ttl=-1)
        with self.assertRaises(pyjwt.ExpiredSignatureError):
            security.decode_access_token(token, secret=SECRET, issuer=ISSUER)

    def test_wrong_secret_rejected(self):
        with self.assertRaises(pyjwt.InvalidTokenError):
            security.decode_access_token(
                self._make(), secret="otro-secret", issuer=ISSUER
            )

    def test_wrong_issuer_rejected(self):
        with self.assertRaises(pyjwt.InvalidTokenError):
            security.decode_access_token(
                self._make(), secret=SECRET, issuer="impostor"
            )


class TestRefreshTokens(unittest.TestCase):
    def test_tokens_are_unique(self):
        self.assertNotEqual(security.new_refresh_token(), security.new_refresh_token())

    def test_hash_is_deterministic_and_opaque(self):
        token = security.new_refresh_token()
        self.assertEqual(
            security.hash_refresh_token(token), security.hash_refresh_token(token)
        )
        self.assertNotIn(token, security.hash_refresh_token(token))


if __name__ == "__main__":
    unittest.main()
