"""
CLI database initializer & admin account helper for MySQL.

Usage:
- Initialize tables & first admin:   python -m backend.app.db.init_db
- Create an additional admin user:   python -m backend.app.db.init_db --add-admin
- Reset password for an existing user: python -m backend.app.db.init_db --reset-password
"""

from __future__ import annotations

import argparse
import getpass
import os

from sqlalchemy import select

from backend.app.core.security import hash_password
from backend.app.db.database import Base, SessionLocal, engine
from backend.app.models import User


def init_tables() -> None:
    Base.metadata.create_all(bind=engine)
    print("Database tables verified/created successfully.")


def _prompt_new_admin(allow_if_admin_exists: bool = False) -> None:
    with SessionLocal() as db:
        if not allow_if_admin_exists:
            existing_admin = db.scalar(select(User).where(User.role == "admin"))
            if existing_admin is not None:
                print(
                    f"Admin user already exists ({existing_admin.email}). "
                    "Use --add-admin to create another or --reset-password to reset."
                )
                return

        email = (os.getenv("SEED_ADMIN_EMAIL") or input("Enter admin email: ")).strip().lower()
        if not email:
            raise ValueError("Email cannot be empty.")

        if db.scalar(select(User).where(User.email == email)) is not None:
            print(f"User '{email}' already exists. Run with --reset-password to change its password.")
            return

        full_name = (os.getenv("SEED_ADMIN_NAME") or input("Enter admin full name: ")).strip()
        password = os.getenv("SEED_ADMIN_PASSWORD") or getpass.getpass("Enter admin password (min 8 chars): ")

        if len(password) < 8:
            raise ValueError("Admin password must be at least 8 characters.")

        admin = User(
            full_name=full_name or "Clinic Administrator",
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print(f"Created admin account: {admin.email}")


def reset_user_password() -> None:
    with SessionLocal() as db:
        users = db.scalars(select(User).order_by(User.id)).all()
        if not users:
            print("No users found in database yet. Run without flags to create the first admin.")
            return

        print("Existing users:")
        for u in users:
            print(f"  - {u.email} (role={u.role}, active={u.is_active})")

        email = input("Enter email to reset password for: ").strip().lower()
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            print(f"No user found with email '{email}'.")
            return

        new_password = getpass.getpass("Enter new password (min 8 chars): ")
        if len(new_password) < 8:
            raise ValueError("Password must be at least 8 characters.")

        user.password_hash = hash_password(new_password)
        user.is_active = True
        db.commit()
        print(f"Password updated successfully for {user.email}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize DR Screening DB and manage CLI admin accounts.")
    parser.add_argument("--add-admin", action="store_true", help="Create another admin user.")
    parser.add_argument("--reset-password", action="store_true", help="Reset password for an existing user.")
    args = parser.parse_args()

    init_tables()
    if args.reset_password:
        reset_user_password()
    elif args.add_admin:
        _prompt_new_admin(allow_if_admin_exists=True)
    else:
        _prompt_new_admin(allow_if_admin_exists=False)
