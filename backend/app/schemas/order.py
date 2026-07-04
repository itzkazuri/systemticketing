from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.models.order import OrderStatus


class OrderItemCreate(BaseModel):
    ticket_type_id: int
    quantity: int


class OrderCreate(BaseModel):
    event_id: int
    items: List[OrderItemCreate]
    notes: Optional[str] = None



class OrderItemResponse(BaseModel):
    id: int
    ticket_type_id: int
    quantity: int
    unit_price: Decimal
    ticket_code: str
    is_used: int
    used_at: Optional[datetime]

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id: int
    order_code: str
    user_id: int
    event_id: int
    total_price: Decimal
    status: OrderStatus
    notes: Optional[str]
    snap_token: Optional[str] = None
    snap_redirect_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []


    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: OrderStatus
    notes: Optional[str] = None


class CheckInRequest(BaseModel):
    ticket_code: str


class MyTicketResponse(BaseModel):
    id: int
    ticket_code: str
    is_used: int
    used_at: Optional[datetime]
    order_code: str
    event_title: str
    event_date: datetime
    event_location: Optional[str]
    event_banner_url: Optional[str]
    ticket_type_name: str

    class Config:
        from_attributes = True

