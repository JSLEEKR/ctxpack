"""Token validation utilities."""

import hashlib


def validate_token(token: str, secret: str) -> bool:
    """Validate an authentication token."""
    if not token or not secret:
        return False
    expected = hashlib.sha256(secret.encode()).hexdigest()[:16]
    return token == expected


def generate_token(secret: str) -> str:
    """Generate a new authentication token."""
    return hashlib.sha256(secret.encode()).hexdigest()[:16]
