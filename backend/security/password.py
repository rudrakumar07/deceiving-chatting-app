"""
Password hashing and verification using bcrypt.
"""

import bcrypt


def hash_password(plain: str) -> str:
    """Hash a plaintext password. Returns the bcrypt hash as a string."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Check a plaintext password against a bcrypt hash."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
