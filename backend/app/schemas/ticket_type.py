from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal
from app.models.ticket_type import TicketStatus


class TicketTypeBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: Decimal
    quota: int
    max_per_order: int = 5
    status: TicketStatus = TicketStatus.available
    open_date: Optional[datetime] = None
    close_date: Optional[datetime] = None


class TicketTypeCreate(TicketTypeBase):
    event_id: int


class TicketTypeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = None
    quota: Optional[int] = None
    max_per_order: Optional[int] = None
    status: Optional[TicketStatus] = None
    open_date: Optional[datetime] = None
    close_date: Optional[datetime] = None


class TicketTypeResponse(TicketTypeBase):
    id: int
    event_id: int
    sold: int
    remaining: int
    is_available: bool
    created_at: datetime

    class Config:
        from_attributes = True
