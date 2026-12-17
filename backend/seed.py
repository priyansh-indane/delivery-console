import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import delete, select

from app.db import Base, SessionLocal, engine
from app.models import Order, OrderStatus as S, Rider, Role, Store, User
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

NAMES = ["Aarav", "Vivaan", "Aditi", "Isha", "Rohan", "Sneha", "Kabir", "Meera",
         "Arjun", "Diya", "Nikhil", "Pooja", "Yash", "Riya", "Karan", "Anaya"]


def ensure_user(db, email, password, name, role):
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, password_hash=hash_password(password), name=name, role=role)
        db.add(user)
        db.flush()
    return user


def minutes(m):
    return timedelta(minutes=m)


def seed_orders(db, stores, riders):
    """Wipes all orders and creates 200 in mixed statuses.
    Active orders are spread so no rider has more than 2 (the business rule)."""
    random.seed(42)
    db.execute(delete(Order))
    now = datetime.now(timezone.utc)

    plan = ([S.DELIVERED] * 140 + [S.CANCELLED] * 34 + [S.PICKED_UP] * 8
            + [S.RIDER_ASSIGNED] * 8 + [S.ACCEPTED] * 4 + [S.PLACED] * 6)
    orders = []
    active_i = 0

    for status in plan:
        store = random.choice(stores)
        o = Order(
            store_id=store.id,
            customer_name=random.choice(NAMES),
            customer_lat=round(random.uniform(21.08, 21.20), 5),
            customer_lng=round(random.uniform(79.02, 79.14), 5),
            amount=Decimal(random.randint(150, 2500)),
            status=status,
        )
        if status == S.DELIVERED:
            o.created_at = now - timedelta(days=random.uniform(0.1, 7))
            o.accepted_at = o.created_at + minutes(random.uniform(1, 3))
            o.assigned_at = o.accepted_at + timedelta(seconds=random.randint(5, 30))
            o.picked_up_at = o.assigned_at + minutes(random.uniform(3, 8))
            o.delivered_at = o.picked_up_at + minutes(random.uniform(6, 20))
            o.rider_id = random.choice(riders).id
        elif status == S.CANCELLED:
            o.created_at = now - timedelta(days=random.uniform(0.1, 7))
            if random.random() < 0.6:  # never accepted: auto-cancelled
                o.cancelled_at = o.created_at + minutes(2)
            else:                      # accepted, then cancelled by admin
                o.accepted_at = o.created_at + minutes(1)
                o.cancelled_at = o.accepted_at + minutes(random.uniform(0.5, 2))
        elif status == S.PICKED_UP:
            o.created_at = now - minutes(random.uniform(12, 15))
            o.accepted_at = o.created_at + minutes(1)
            o.assigned_at = o.accepted_at + timedelta(seconds=10)
            o.picked_up_at = o.assigned_at + minutes(2)
            o.rider_id = riders[active_i % len(riders)].id
            active_i += 1
        elif status == S.RIDER_ASSIGNED:
            o.created_at = now - minutes(random.uniform(3, 6))
            o.accepted_at = o.created_at + timedelta(seconds=30)
            o.assigned_at = o.accepted_at + timedelta(seconds=10)
            o.rider_id = riders[active_i % len(riders)].id
            active_i += 1
        elif status == S.ACCEPTED:
            o.created_at = now - timedelta(seconds=30)
            o.accepted_at = now
        else:  # PLACED
            o.created_at = now
        orders.append(o)

    orders.sort(key=lambda o: o.created_at)  # ids grow with time
    db.add_all(orders)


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
        db.flush()

        stores = db.scalars(select(Store).order_by(Store.id)).all()
        riders = db.scalars(select(Rider).order_by(Rider.id)).all()
        seed_orders(db, stores, riders)
        db.commit()
    print("Seeded admin, 10 riders, 5 stores and 200 orders.")


if __name__ == "__main__":
    main()