import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus, Rider, Store, utcnow

MAX_ACTIVE_ORDERS = 2
ACTIVE_STATUSES = [OrderStatus.RIDER_ASSIGNED, OrderStatus.PICKED_UP]


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def try_assign(db: Session, order_id: int) -> bool:
    """Give an accepted order to the nearest rider who has fewer than 2 active orders.

    Everything happens in one transaction:
    1. Lock the order row (and make sure it is still 'accepted').
    2. Lock ALL rider rows in id order. Two assignments running at the same time
       now take turns, so the 2-order limit cannot be broken by a race.
    3. Count each rider's active orders (rider_assigned or picked_up).
    4. Pick the nearest rider to the store among those with fewer than 2.
    Returns True if assigned, False if nobody is free (order stays 'accepted').
    """
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.status == OrderStatus.ACCEPTED)
        .with_for_update()
    )
    if order is None:
        db.rollback()
        return False

    store = db.get(Store, order.store_id)
    riders = db.scalars(select(Rider).order_by(Rider.id).with_for_update()).all()

    counts = dict(
        db.execute(
            select(Order.rider_id, func.count())
            .where(Order.status.in_(ACTIVE_STATUSES), Order.rider_id.is_not(None))
            .group_by(Order.rider_id)
        ).all()
    )

    free = [r for r in riders if counts.get(r.id, 0) < MAX_ACTIVE_ORDERS]
    if not free:
        db.rollback()  # release the locks
        return False

    nearest = min(free, key=lambda r: haversine_km(r.lat, r.lng, store.lat, store.lng))
    order.rider_id = nearest.id
    order.status = OrderStatus.RIDER_ASSIGNED
    order.assigned_at = utcnow()
    db.commit()
    return True