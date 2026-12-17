"""Management commands:  python -m app.cli <command>

  load-countries                        load/refresh the countries table (idempotent)
  create-admin EMAIL USERNAME           create a verified admin (prompts for password)
"""
import argparse
import getpass
import sys

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import User
from app.models.enums import AccountType
from app.repositories import user_repo
from app.schemas.auth import validate_password_strength
from app.services.country_service import load_countries


def create_admin(db, email: str, username: str, password: str) -> User:
    validate_password_strength(password)
    if user_repo.get_by_email(db, email) or user_repo.get_by_username(db, username):
        raise SystemExit("A user with that email or username already exists")
    user = User(email=email.lower(), username=username, hashed_password=hash_password(password),
                role_id=user_repo.get_role(db, "admin").id, account_type=AccountType.PERSONAL,
                is_active=True, is_email_verified=True)
    db.add(user)
    db.commit()
    return user


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("load-countries")
    adm = sub.add_parser("create-admin")
    adm.add_argument("email")
    adm.add_argument("username")
    args = parser.parse_args(argv)
    with SessionLocal() as db:
        if args.cmd == "load-countries":
            print(f"Loaded/updated {load_countries(db)} countries")
        elif args.cmd == "create-admin":
            password = getpass.getpass("Password: ")
            user = create_admin(db, args.email, args.username, password)
            print(f"Admin created: {user.email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
