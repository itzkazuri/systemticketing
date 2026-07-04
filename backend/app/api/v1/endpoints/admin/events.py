from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.user import User
from app.models.event import Event, EventImage, EventStatus
from app.schemas.event import EventCreate, EventUpdate, EventResponse, EventListResponse
from app.services.storage_service import StorageService

router = APIRouter(prefix="/admin/events", tags=["Admin - Events"])


@router.get("", response_model=List[EventListResponse])
def list_events(
    search: Optional[str] = Query(None),
    status: Optional[EventStatus] = Query(None),
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    q = db.query(Event)
    if search:
        q = q.filter(Event.title.ilike(f"%{search}%"))
    if status:
        q = q.filter(Event.status == status)
    return q.order_by(Event.event_date.desc()).offset(skip).limit(limit).all()


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    event = Event(**body.model_dump(), created_by=current_user.id)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")
    return event


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    body: EventUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(event, field, val)
    db.commit()
    db.refresh(event)
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")
    db.delete(event)
    db.commit()


@router.post("/{event_id}/banner")
async def upload_banner(
    event_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")

    storage = StorageService()
    url = await storage.upload_image(file, folder=f"events/{event_id}/banner")
    event.banner_url = url
    db.commit()
    return {"banner_url": url}


@router.post("/{event_id}/images")
async def upload_image(
    event_id: int,
    file: UploadFile = File(...),
    sort_order: int = Form(0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")

    storage = StorageService()
    url = await storage.upload_image(file, folder=f"events/{event_id}/gallery")
    image = EventImage(event_id=event_id, image_url=url, sort_order=sort_order)
    db.add(image)
    db.commit()
    db.refresh(image)
    return {"id": image.id, "image_url": url}


@router.delete("/{event_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_image(
    event_id: int,
    image_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    image = db.query(EventImage).filter(
        EventImage.id == image_id, EventImage.event_id == event_id
    ).first()
    if not image:
        raise HTTPException(status_code=404, detail="Gambar tidak ditemukan.")
    db.delete(image)
    db.commit()
