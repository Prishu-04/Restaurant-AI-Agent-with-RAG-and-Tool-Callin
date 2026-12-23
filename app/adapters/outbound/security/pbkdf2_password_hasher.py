"""Versioned PBKDF2 password hashing using only Python's standard library."""

import base64
import hashlib
import hmac
import os


class Pbkdf2PasswordHasher:
    ITERATIONS = 600_000
    _DUMMY_SALT = b"staff-login-constant-work"
    _DUMMY_HASH = hashlib.pbkdf2_hmac("sha256", b"invalid", _DUMMY_SALT, ITERATIONS)

    def hash(self, password: str) -> str:
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, self.ITERATIONS)
        return (
            f"pbkdf2_sha256${self.ITERATIONS}$"
            f"{base64.urlsafe_b64encode(salt).decode()}$"
            f"{base64.urlsafe_b64encode(digest).decode()}"
        )

    def verify(self, password: str, encoded: str) -> bool:
        try:
            algorithm, iterations, salt_text, digest_text = encoded.split("$")
            if algorithm != "pbkdf2_sha256":
                raise ValueError("Unsupported password hash")
            salt = base64.urlsafe_b64decode(salt_text)
            expected = base64.urlsafe_b64decode(digest_text)
            rounds = int(iterations)
            if not 100_000 <= rounds <= 2_000_000 or len(salt) != 16 or len(expected) != 32:
                raise ValueError("Invalid password hash")
            supplied = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
        except (ValueError, TypeError):
            hashlib.pbkdf2_hmac("sha256", password.encode(), self._DUMMY_SALT, self.ITERATIONS)
            return False
        return hmac.compare_digest(supplied, expected)
