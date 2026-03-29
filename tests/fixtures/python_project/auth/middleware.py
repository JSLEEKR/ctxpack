"""Authentication middleware for request validation."""

from auth.validators import validate_token


class AuthMiddleware:
    """Middleware that validates authentication tokens."""

    def __init__(self, secret_key: str):
        self.secret_key = secret_key

    def process_request(self, request):
        """Process incoming request and validate auth token."""
        token = request.get("Authorization", "")
        if not validate_token(token, self.secret_key):
            raise PermissionError("Invalid token")
        return request

    def refresh_token(self, old_token: str) -> str:
        """Refresh an expired token."""
        return f"refreshed_{old_token}"
