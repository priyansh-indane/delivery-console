from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.services.assignment import try_assign

from app.db import get_db
from app.models import Order, OrderStatus, Rider, Role, Store, User
from app.schemas import OrderCreate, OrderOut
from app.security import require_role
from app.services.orders import transition

router = APIRouter(prefix="/orders", tags=["orders"])

admin_only = require_role(Role.ADMIN)
any_user = require_role(Role.ADMIN, Role.RIDER)


def _load(db: Session, order_id: int) -> Order | None:
    return db.scalar(
        select(Order)
        .options(joinedload(Order.store))
        .where(Order.id == order_id)
        .execution_options(populate_existing=True)
    )


def _rider_id_for(db: Session, user: User) -> int | None:
    return db.scalar(select(Rider.id).where(Rider.user_id == user.id))


def _change_status(db: Session, order_id: int, target: OrderStatus) -> Order:
    order = _load(db, order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    if not transition(db, order_id, target):
        current = _load(db, order_id).status
        raise HTTPException(409, f"Cannot move order from '{current.value}' to '{target.value}'")
    return _load(db, order_id)


@router.post("", response_model=OrderOut, status_code=201)
def create_order(data: OrderCreate, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    if db.get(Store, data.store_id) is None:
        raise HTTPException(404, "Store not found")
    order = Order(**data.model_dump())
    db.add(order)
    db.commit()
    return _load(db, order.id)


@router.get("", response_model=list[OrderOut])
def list_orders(
    status: OrderStatus | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(any_user),
):
    query = select(Order).options(joinedload(Order.store)).order_by(Order.id.desc())
    if status is not None:
        query = query.where(Order.status == status)
    if user.role == Role.RIDER:
        rider_id = _rider_id_for(db, user)
        if rider_id is None:
            return []
        query = query.where(Order.rider_id == rider_id)
    return db.scalars(query.limit(limit).offset(offset)).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(any_user)):
    order = _load(db, order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    if user.role == Role.RIDER and order.rider_id != _rider_id_for(db, user):
        raise HTTPException(404, "Order not found")  # don't reveal other riders' orders
    return order


@router.post("/{order_id}/accept", response_model=OrderOut)
def accept_order(order_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    _change_status(db, order_id, OrderStatus.ACCEPTED)
    try_assign(db, order_id)  # if no rider is free, the order stays 'accepted'
    return _load(db, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return _change_status(db, order_id, OrderStatus.CANCELLED)

