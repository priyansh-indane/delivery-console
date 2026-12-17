from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from decimal import Decimal

from app.models import OrderStatus, Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    role: Role


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class StoreCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class StoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    lat: float
    lng: float


class OrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    store_id: int = Field(gt=0)
    customer_name: str = Field(min_length=1, max_length=100)
    customer_lat: float = Field(ge=-90, le=90)
    customer_lng: float = Field(ge=-180, le=180)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    rider_id: int | None
    customer_name: str
    customer_lat: float
    customer_lng: float
    amount: float
    status: OrderStatus
    created_at: datetime
    accepted_at: datetime | None = None
    assigned_at: datetime | None = None
    picked_up_at: datetime | None = None
    delivered_at: datetime | None = None
    cancelled_at: datetime | None = None
    store: StoreOut
    
class RiderOut(BaseModel):
    id: int
    name: str
    lat: float
    lng: float
    active_orders: list[OrderOut] = []