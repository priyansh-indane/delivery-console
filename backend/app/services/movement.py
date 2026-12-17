import math
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import Order, OrderStatus as S, Rider, utcnow
from app.services.assignment import ACTIVE_STATUSES, try_assign
from app.services.orders import transition

M_PER_DEG = 111_320.0  # metres per degree of latitude


def step_towards(lat, lng, tlat, tlng, step_m):
    """Move up to step_m metres from (lat, lng) towards the target.
    Returns (new_lat, new_lng, arrived)."""
    dy = (tlat - lat) * M_PER_DEG
    dx = (tlng - lng) * M_PER_DEG * math.cos(math.radians(lat))
    dist = math.hypot(dx, dy)
    if dist <= step_m:
        return tlat, tlng, True  # close enough: snap to the target
    f = step_m / dist
    return lat + (tlat - lat) * f, lng + (tlng - lng) * f, False


def auto_cancel(db: Session) -> int:
    """Cancel orders that were not accepted within the time limit.
    Only 'placed' orders match, so an order accepted a moment earlier is never cancelled."""
    cutoff = utcnow() - timedelta(seconds=settings.auto_cancel_seconds)
    result = db.execute(
        update(Order)
        .where(Order.status == S.PLACED, Order.created_at < cutoff)
        .values(status=S.CANCELLED, cancelled_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return result.rowcount


def retry_unassigned(db: Session) -> None:
    """Accepted orders that found no free rider get another chance, oldest first."""
    ids = db.scalars(
        select(Order.id)
        .where(Order.status == S.ACCEPTED, Order.rider_id.is_(None))
        .order_by(Order.accepted_at, Order.id)
    ).all()
    for order_id in ids:
        if not try_assign(db, order_id):
            break  # nobody is free, so later orders can't be assigned either


def move_riders(db: Session) -> None:
    """One movement tick. Each rider with active orders takes one step towards
    the target of their OLDEST active order:
      rider_assigned -> go to the store; on arrival the order becomes picked_up
      picked_up      -> go to the customer; on arrival the order becomes delivered
    """
    step_m = settings.rider_speed_mps * settings.tick_seconds

    riders = db.scalars(select(Rider)).all()
    orders = db.scalars(
        select(Order)
        .options(joinedload(Order.store))
        .where(Order.status.in_(ACTIVE_STATUSES), Order.rider_id.is_not(None))
        .order_by(Order.assigned_at, Order.id)
    ).all()

    queues: dict[int, list[Order]] = {}
    for o in orders:
        queues.setdefault(o.rider_id, []).append(o)

    for rider in riders:
        queue = queues.get(rider.id)
        if not queue:
            continue  # idle riders stay where they are
        order = queue[0]
        if order.status == S.RIDER_ASSIGNED:
            tlat, tlng, next_status = order.store.lat, order.store.lng, S.PICKED_UP
        else:
            tlat, tlng, next_status = order.customer_lat, order.customer_lng, S.DELIVERED

        rider.lat, rider.lng, arrived = step_towards(rider.lat, rider.lng, tlat, tlng, step_m)
        if arrived:
            transition(db, order.id, next_status)  # also commits the rider's new position
    db.commit()