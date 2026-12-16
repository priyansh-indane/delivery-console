from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Role, Store, User
from app.schemas import StoreCreate, StoreOut
from app.security import require_role

router = APIRouter(prefix="/stores", tags=["stores"])


@router.get("", response_model=list[StoreOut])
def list_stores(db: Session = Depends(get_db), _: User = Depends(require_role(Role.ADMIN, Role.RIDER))):
    return db.scalars(select(Store).order_by(Store.id)).all()


@router.post("", response_model=StoreOut, status_code=201)
def create_store(data: StoreCreate, db: Session = Depends(get_db), _: User = Depends(require_role(Role.ADMIN))):
    store = Store(**data.model_dump())
    db.add(store)
    db.commit()
    return store