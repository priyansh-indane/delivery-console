from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Rider, Role, User
from app.security import hash_password


def ensure_user(db, email, password, name, role):
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, password_hash=hash_password(password), name=name, role=role)
        db.add(user)
        db.flush()
    return user


def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        ensure_user(db, "admin@example.com", "Admin@123", "Admin", Role.ADMIN)
        rider_user = ensure_user(db, "rider1@example.com", "Rider@123", "Rider One", Role.RIDER)
        if db.scalar(select(Rider).where(Rider.user_id == rider_user.id)) is None:
            db.add(Rider(user_id=rider_user.id, name="Rider One", lat=21.1458, lng=79.0882))  # Nagpur
        db.commit()
    print("Seeded demo users.")


if __name__ == "__main__":
    main()