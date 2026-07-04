from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.user import User
from app.models.order import Order, OrderItem, OrderStatus
from app.schemas.order import OrderResponse, OrderStatusUpdate, CheckInRequest

router = APIRouter(prefix="/admin/orders", tags=["Admin - Orders"])


@router.get("", response_model=List[OrderResponse])
def list_orders(
    event_id: Optional[int] = Query(None),
    status: Optional[OrderStatus] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    q = db.query(Order)
    if event_id:
        q = q.filter(Order.event_id == event_id)
    if status:
        q = q.filter(Order.status == status)
    if search:
        q = q.filter(Order.order_code.ilike(f"%{search}%"))
    return q.order_by(Order.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order tidak ditemukan.")
    return order


@router.put("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    body: OrderStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order tidak ditemukan.")

    order.status = body.status
    if body.notes:
        order.notes = body.notes
    db.commit()
    db.refresh(order)
    return order


@router.post("/checkin", status_code=status.HTTP_200_OK)
def check_in_ticket(
    body: CheckInRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    item = db.query(OrderItem).filter(OrderItem.ticket_code == body.ticket_code).first()
    if not item:
        raise HTTPException(status_code=404, detail="Kode tiket tidak ditemukan.")
    if item.is_used:
        raise HTTPException(
            status_code=400,
            detail=f"Tiket sudah digunakan pada {item.used_at}.",
        )
    if item.order.status != OrderStatus.paid:
        raise HTTPException(
            status_code=400,
            detail="Tiket belum dibayar atau sudah dibatalkan.",
        )

    item.is_used = 1
    item.used_at = datetime.utcnow()
    db.commit()
    return {"message": "Check-in berhasil.", "ticket_code": body.ticket_code}


@router.get("/stats/summary")
def order_summary(db: Session = Depends(get_db), _: User = Depends(get_current_admin)):
    from sqlalchemy import func
    from app.models.event import Event

    total_orders    = db.query(func.count(Order.id)).scalar()
    paid_orders     = db.query(func.count(Order.id)).filter(Order.status == "paid").scalar()
    total_revenue   = db.query(func.sum(Order.total_price)).filter(Order.status == "paid").scalar() or 0
    total_events    = db.query(func.count(Event.id)).scalar()
    total_members   = db.query(func.count(User.id)).filter(User.role == "member").scalar()

    return {
        "total_orders":  total_orders,
        "paid_orders":   paid_orders,
        "total_revenue": float(total_revenue),
        "total_events":  total_events,
        "total_members": total_members,
    }
