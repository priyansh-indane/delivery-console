from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Order, Rider, Role, User
from app.schemas import RiderOut
from app.security import require_role
from app.services.assignment import ACTIVE_STATUSES

router = APIRouter(prefix="/riders", tags=["riders"])


def _active_orders_by_rider(db: Session) -> dict[int, list[Order]]:
    orders = db.scalars(
        select(Order)
        .options(joinedload(Order.store))
        .where(Order.status.in_(ACTIVE_STATUSES), Order.rider_id.is_not(None))
        .order_by(Order.assigned_at, Order.id)
    ).all()
    grouped: dict[int, list[Order]] = {}
    for o in orders:
        grouped.setdefault(o.rider_id, []).append(o)
    return grouped


def _out(rider: Rider, grouped: dict[int, list[Order]]) -> RiderOut:
    return RiderOut.model_validate(
        {"id": rider.id, "name": rider.name, "lat": rider.lat, "lng": rider.lng,
         "active_orders": grouped.get(rider.id, [])},
        from_attributes=True,
    )


@router.get("", response_model=list[RiderOut])
def list_riders(db: Session = Depends(get_db), _: User = Depends(require_role(Role.ADMIN))):
    """All riders with live position and active orders (this feeds the admin map)."""
    grouped = _active_orders_by_rider(db)
    riders = db.scalars(select(Rider).order_by(Rider.id)).all()
    return [_out(r, grouped) for r in riders]


@router.get("/me", response_model=RiderOut)
def my_profile(db: Session = Depends(get_db), user: User = Depends(require_role(Role.RIDER))):
    rider = db.scalar(select(Rider).where(Rider.user_id == user.id))
    if rider is None:
        raise HTTPException(404, "Rider profile not found")
    return _out(rider, _active_orders_by_rider(db))