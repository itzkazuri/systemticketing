from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.event import EventStatus


class EventImageResponse(BaseModel):
    id: int
    image_url: str
    sort_order: int

    class Config:
        from_attributes = True


class EventBase(BaseModel):
    title: str
    description: Optional[str] = None
    location: Optional[str] = None
    event_date: datetime
    status: EventStatus = EventStatus.draft


class EventCreate(EventBase):
    pass


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    event_date: Optional[datetime] = None
    status: Optional[EventStatus] = None
    banner_url: Optional[str] = None


class EventResponse(EventBase):
    id: int
    banner_url: Optional[str]
    created_by: int
    created_at: datetime
    updated_at: datetime
    images: List[EventImageResponse] = []

    class Config:
        from_attributes = True


class EventListResponse(BaseModel):
    id: int
    title: str
    location: Optional[str]
    event_date: datetime
    status: EventStatus
    banner_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
