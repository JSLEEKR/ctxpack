"""Main application entry point."""

from auth.middleware import AuthMiddleware
from models.user import User

# Application configuration
APP_NAME = "TestApp"
VERSION = "1.0.0"


def create_app(secret_key: str):
    """Create and configure the application."""
    middleware = AuthMiddleware(secret_key)
    return {"name": APP_NAME, "middleware": middleware}


def get_user(user_id: int) -> User:
    """Get a user by ID."""
    return User(name="test", email="test@example.com")
