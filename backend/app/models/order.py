from app.core.database import Base
from sqlalchemy import Column, Integer, String, Numeric, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
import secrets


class OrderStatus(str, enum.Enum):
    pending   = "pending"
    paid      = "paid"
    cancelled = "cancelled"
    refunded  = "refunded"


class Order(Base):
    __tablename__ = "orders"

    id          = Column(Integer, primary_key=True, index=True)
    order_code  = Column(String(20), unique=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    event_id    = Column(Integer, ForeignKey("events.id"), nullable=False)
    total_price = Column(Numeric(12, 2), nullable=False)
    status      = Column(Enum(OrderStatus), default=OrderStatus.pending)
    notes             = Column(String(500), nullable=True)
    snap_token        = Column(String(255), nullable=True)
    snap_redirect_url = Column(String(500), nullable=True)
    created_at        = Column(DateTime, default=datetime.utcnow)
    updated_at        = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


    user        = relationship("User", back_populates="orders")
    event       = relationship("Event", back_populates="orders")
    items       = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.order_code:
            self.order_code = "TKT-" + secrets.token_hex(4).upper()


class OrderItem(Base):
    __tablename__ = "order_items"

    id             = Column(Integer, primary_key=True, index=True)
    order_id       = Column(Integer, ForeignKey("orders.id"), nullable=False)
    ticket_type_id = Column(Integer, ForeignKey("ticket_types.id"), nullable=False)
    quantity       = Column(Integer, nullable=False)
    unit_price     = Column(Numeric(12, 2), nullable=False)
    ticket_code    = Column(String(50), unique=True, index=True)   # kode unik tiket
    is_used        = Column(Integer, default=0)                    # 0=unused, 1=checked-in
    used_at        = Column(DateTime, nullable=True)
    created_at     = Column(DateTime, default=datetime.utcnow)

    order       = relationship("Order", back_populates="items")
    ticket_type = relationship("TicketType", back_populates="order_items")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.ticket_code:
            self.ticket_code = "TC-" + secrets.token_hex(6).upper()
