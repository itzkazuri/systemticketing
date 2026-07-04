from app.core.database import Base
from sqlalchemy import Column, Integer, String, Numeric, DateTime, Enum, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum


class TicketStatus(str, enum.Enum):
    available  = "available"
    sold_out   = "sold_out"
    closed     = "closed"


class TicketType(Base):
    __tablename__ = "ticket_types"

    id            = Column(Integer, primary_key=True, index=True)
    event_id      = Column(Integer, ForeignKey("events.id"), nullable=False)
    name          = Column(String(100), nullable=False)        # VIP, Regular, dll
    description   = Column(String(500), nullable=True)
    price         = Column(Numeric(12, 2), nullable=False)
    quota         = Column(Integer, nullable=False)
    sold          = Column(Integer, default=0)
    max_per_order = Column(Integer, default=5)
    status        = Column(Enum(TicketStatus), default=TicketStatus.available)
    open_date     = Column(DateTime, nullable=True)
    close_date    = Column(DateTime, nullable=True)
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    event       = relationship("Event", back_populates="ticket_types")
    order_items = relationship("OrderItem", back_populates="ticket_type")

    @property
    def remaining(self) -> int:
        return self.quota - self.sold

    @property
    def is_available(self) -> bool:
        now = datetime.utcnow()
        if self.status != TicketStatus.available:
            return False
        if self.open_date and now < self.open_date:
            return False
        if self.close_date and now > self.close_date:
            return False
        return self.remaining > 0
