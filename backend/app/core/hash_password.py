"""Generate a bcrypt hash for ADMIN_PASSWORD_HASH and a random ADMIN_JWT_SECRET.

Usage (from the backend folder):
    python -m app.core.hash_password

The password is read without echo and is never printed or stored.
Copy the two printed lines into backend/.env (which is ignored by Git).
"""
from __future__ import annotations

import getpass
import secrets
import sys

from app.core.security import hash_password


def main() -> int:
    password = getpass.getpass("New administrator password (min 12 characters): ")
    if len(password) < 12:
        print("Password is too short.", file=sys.stderr)
        return 1
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.", file=sys.stderr)
        return 1
    try:
        hashed = hash_password(password)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"ADMIN_PASSWORD_HASH='{hashed}'")
    print(f"ADMIN_JWT_SECRET={secrets.token_urlsafe(48)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
