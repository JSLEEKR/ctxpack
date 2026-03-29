"""User model."""


class User:
    """Represents a user in the system."""

    def __init__(self, name: str, email: str):
        self.name = name
        self.email = email
        self.is_active = True

    def deactivate(self):
        """Deactivate the user account."""
        self.is_active = False

    def update_email(self, new_email: str):
        """Update user email address."""
        self.email = new_email
