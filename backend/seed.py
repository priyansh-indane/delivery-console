from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Rider, Role, Store, User
from app.security import hash_password

STORES = [
    ("FreshMart Sitabuldi", 21.1458, 79.0882),
    ("Daily Basket Dharampeth", 21.1350, 79.0650),
    ("Spice Kitchen Sadar", 21.1650, 79.0800),
    ("Green Grocers Manish Nagar", 21.0900, 79.0700),
    ("Quick Bites Trimurti Nagar", 21.1100, 79.1100),
]

RIDERS = [
    ("Rider One", 21.1458, 79.0882),
    ("Rider Two", 21.1350, 79.0650),
    ("Rider Three", 21.1650, 79.0800),
    ("Rider Four", 21.0900, 79.0700),
    ("Rider Five", 21.1100, 79.1100),
    ("Rider Six", 21.1550, 79.1200),
    ("Rider Seven", 21.1250, 79.0450),
    ("Rider Eight", 21.1800, 79.0600),
    ("Rider Nine", 21.1000, 79.0900),
    ("Rider Ten", 21.1400, 79.1000),
]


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

        for i, (name, lat, lng) in enumerate(RIDERS, start=1):
            user = ensure_user(db, f"rider{i}@example.com", "Rider@123", name, Role.RIDER)
            if db.scalar(select(Rider).where(Rider.user_id == user.id)) is None:
                db.add(Rider(user_id=user.id, name=name, lat=lat, lng=lng))

        if db.scalar(select(Store)) is None:
            db.add_all([Store(name=n, lat=lat, lng=lng) for n, lat, lng in STORES])

        db.commit()
    print("Seeded admin, 10 riders and 5 stores.")


if __name__ == "__main__":
    main()