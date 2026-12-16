from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus as S, utcnow

# The single source of truth for what is allowed.
ALLOWED_TRANSITIONS: dict[S, set[S]] = {
    S.PLACED: {S.ACCEPTED, S.CANCELLED},
    S.ACCEPTED: {S.RIDER_ASSIGNED, S.CANCELLED},
    S.RIDER_ASSIGNED: {S.PICKED_UP},
    S.PICKED_UP: {S.DELIVERED},
    S.DELIVERED: set(),
    S.CANCELLED: set(),
}

# Which timestamp column to stamp when entering a status.
TIMESTAMP_FIELD = {
    S.ACCEPTED: "accepted_at",
    S.RIDER_ASSIGNED: "assigned_at",
    S.PICKED_UP: "picked_up_at",
    S.DELIVERED: "delivered_at",
    S.CANCELLED: "cancelled_at",
}


def valid_sources(target: S) -> list[S]:
    """Statuses from which `target` may be entered, derived from the map above."""
    return [src for src, targets in ALLOWED_TRANSITIONS.items() if target in targets]


def transition(db: Session, order_id: int, target: S, **extra) -> bool:
    """Atomically move an order to `target`.

    One conditional UPDATE: it only matches if the order is *currently* in a
    status that may legally lead to `target`. If someone else changed the order
    first (or the step would skip), 0 rows match and we return False.
    """
    values = {"status": target, TIMESTAMP_FIELD[target]: utcnow(), **extra}
    result = db.execute(
        update(Order)
        .where(Order.id == order_id, Order.status.in_(valid_sources(target)))
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return result.rowcount == 1