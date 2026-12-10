

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError, InvalidHashError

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
