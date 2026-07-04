from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.user import User
from app.models.ticket_type import TicketType
from app.models.event import Event
from app.schemas.ticket_type import TicketTypeCreate, TicketTypeUpdate, TicketTypeResponse

router = APIRouter(prefix="/admin/tickets", tags=["Admin - Tickets"])


@router.get("/event/{event_id}", response_model=List[TicketTypeResponse])
def list_tickets_by_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")
    return db.query(TicketType).filter(TicketType.event_id == event_id).all()


@router.post("", response_model=TicketTypeResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    body: TicketTypeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    event = db.query(Event).filter(Event.id == body.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan.")
    ticket = TicketType(**body.model_dump())
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("/{ticket_id}", response_model=TicketTypeResponse)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    ticket = db.query(TicketType).filter(TicketType.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Tipe tiket tidak ditemukan.")
    return ticket


@router.put("/{ticket_id}", response_model=TicketTypeResponse)
def update_ticket(
    ticket_id: int,
    body: TicketTypeUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    ticket = db.query(TicketType).filter(TicketType.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Tipe tiket tidak ditemukan.")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(ticket, field, val)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    ticket = db.query(TicketType).filter(TicketType.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Tipe tiket tidak ditemukan.")
    if ticket.sold > 0:
        raise HTTPException(
            status_code=400,
            detail="Tidak bisa hapus tipe tiket yang sudah ada penjualan.",
        )
    db.delete(ticket)
    db.commit()
