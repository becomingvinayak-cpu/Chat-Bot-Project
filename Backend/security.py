

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError, InvalidHashError

import secrets
import hashlib

# Configure Argon2id password hashing
password_hasher = PasswordHasher(
    type=Type.ID
)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return password_hasher.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against its stored Argon2id hash."""
    try:
        return password_hasher.verify(stored_hash, password)

    except (VerificationError, InvalidHashError):
        return False


# Generate a secure session token
def generate_session_token() -> str:

    return secrets.token_urlsafe(32)


# Hash a token using SHA-256 
def hash_session_token(token: str) -> str:

    return hashlib.sha256(
        token.encode('utf-8')
    ).hexdigest()