
# backend/app/auth.py

"""Compatibility imports for existing authentication routes."""

from .security import hash_password, verify_password

__all__ = ["hash_password", "verify_password"]
