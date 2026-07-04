from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.event import Event, EventStatus
from app.schemas.event import EventListResponse, EventResponse

router = APIRouter(prefix="/events", tags=["Events (Member/Public)"])


@router.get("", response_model=List[EventListResponse])
def list_active_events(
    search: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    # Member/Publik hanya bisa melihat event yang berstatus "published"
    q = db.query(Event).filter(Event.status == EventStatus.published)
    if search:
        q = q.filter(Event.title.ilike(f"%{search}%") | Event.location.ilike(f"%{search}%"))
    return q.order_by(Event.event_date.asc()).offset(skip).limit(limit).all()


@router.get("/{event_id}", response_model=EventResponse)
def get_event_detail(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id, Event.status == EventStatus.published).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan atau belum dipublikasikan.")
    return event
