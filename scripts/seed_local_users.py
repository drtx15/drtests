import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from platform_api import Base, SessionLocal, User, UserRole, engine, hash_password


DEFAULT_PASSWORD = "ChangeMe123!"

SEED_USERS = [
    ("Eirc", "eirc@testerapp.dev", UserRole.SUPER_ADMIN.value),
    ("Eric", "eric@testerapp.dev", UserRole.SUPER_ADMIN.value),
    ("Sam", "sam@testerapp.dev", UserRole.ADMIN.value),
    ("Aaron", "aaron@testerapp.dev", UserRole.USER.value),
    ("Nathan", "nathan@testerapp.dev", UserRole.USER.value),
    ("Tom", "tom@testerapp.dev", UserRole.USER.value),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    created: list[str] = []
    updated: list[str] = []
    try:
        for username, email, role in SEED_USERS:
            user = db.query(User).filter((User.username == username) | (User.email == email)).first()
            if user is None:
                user = User(
                    username=username,
                    email=email,
                    password_hash=hash_password(DEFAULT_PASSWORD),
                    role=role,
                    credits=0,
                    is_active=True,
                )
                db.add(user)
                created.append(username)
            else:
                user.username = username
                user.email = email
                user.role = role
                user.is_active = True
                updated.append(username)
        db.commit()
    finally:
        db.close()

    print(f"created: {', '.join(created) or 'none'}")
    print(f"updated: {', '.join(updated) or 'none'}")
    print(f"temporary password: {DEFAULT_PASSWORD}")


if __name__ == "__main__":
    main()
