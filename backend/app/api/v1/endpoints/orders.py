from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.order import Order, OrderItem, OrderStatus
from app.models.ticket_type import TicketType
from app.models.event import Event, EventStatus
from app.schemas.order import OrderCreate, OrderResponse, MyTicketResponse

router = APIRouter(prefix="/orders", tags=["Orders (Member)"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_user_order(
    body: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Cek apakah event ada dan aktif
    event = db.query(Event).filter(Event.id == body.event_id, Event.status == EventStatus.published).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan atau belum dipublikasikan.")

    if not body.items:
        raise HTTPException(status_code=400, detail="Paling sedikit harus memilih 1 tiket.")

    total_price = Decimal("0.00")
    order_items_to_create = []

    # 2. Proses item tiket
    for item in body.items:
        ticket_type = db.query(TicketType).filter(
            TicketType.id == item.ticket_type_id,
            TicketType.event_id == body.event_id
        ).first()

        if not ticket_type:
            raise HTTPException(
                status_code=404,
                detail=f"Tipe tiket dengan ID {item.ticket_type_id} tidak ditemukan untuk event ini."
            )

        if not ticket_type.is_available:
            raise HTTPException(
                status_code=400,
                detail=f"Tipe tiket '{ticket_type.name}' saat ini tidak tersedia."
            )

        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail="Jumlah tiket harus lebih besar dari 0.")

        if item.quantity > ticket_type.max_per_order:
            raise HTTPException(
                status_code=400,
                detail=f"Maksimal pembelian untuk tipe '{ticket_type.name}' adalah {ticket_type.max_per_order} tiket."
            )

        if ticket_type.remaining < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Kuota tiket '{ticket_type.name}' tidak mencukupi. Sisa kuota: {ticket_type.remaining}."
            )

        # Hitung subtotal
        subtotal = ticket_type.price * item.quantity
        total_price += subtotal

        # Potong kuota langsung saat order dibuat (Booking kuota)
        ticket_type.sold += item.quantity

        # Siapkan tiket unit
        for _ in range(item.quantity):
            order_items_to_create.append(
                OrderItem(
                    ticket_type_id=ticket_type.id,
                    quantity=1,
                    unit_price=ticket_type.price,
                )
            )

    # 3. Simpan Order
    order = Order(
        user_id=current_user.id,
        event_id=body.event_id,
        total_price=total_price,
        status=OrderStatus.pending,
        notes=body.notes,
    )
    db.add(order)
    db.flush()  # Dapatkan ID order terlebih dahulu

    for order_item in order_items_to_create:
        order_item.order_id = order.id
        db.add(order_item)

    # 4. Integrasi Midtrans Snap
    from app.services.midtrans_service import MidtransService

    
    midtrans = MidtransService()
    
    # Buat detail item untuk Midtrans
    items_details = []
    # Kelompokkan tiket per tipe tiket untuk item details
    for item in body.items:
        t_type = db.query(TicketType).filter(TicketType.id == item.ticket_type_id).first()
        items_details.append({
            'id': str(t_type.id),
            'price': int(t_type.price),
            'quantity': item.quantity,
            'name': f"{event.title} - {t_type.name}"
        })

    try:
        snap_res = midtrans.create_snap_transaction(order, current_user, items_details)
        order.snap_token = snap_res['token']
        order.snap_redirect_url = snap_res['redirect_url']
    except Exception as e:
        # Jika gagal inisialisasi Midtrans, batalkan order (rollback kuota)
        for item in body.items:
            t_type = db.query(TicketType).filter(TicketType.id == item.ticket_type_id).first()
            t_type.sold -= item.quantity
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gagal memproses pembayaran Midtrans: {e}"
        )

    db.commit()
    db.refresh(order)
    return order



@router.get("", response_model=List[OrderResponse])
def list_my_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Order).filter(Order.user_id == current_user.id).order_by(Order.created_at.desc()).all()


@router.get("/my-orders", response_model=List[OrderResponse])
def list_my_orders_explicit(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Alias eksplisit untuk mendapatkan daftar order milik member
    """
    return db.query(Order).filter(Order.user_id == current_user.id).order_by(Order.created_at.desc()).all()


@router.get("/my-tickets", response_model=List[MyTicketResponse])
def list_my_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Mendapatkan daftar tiket (e-ticket) aktif milik member yang sudah lunas (Paid)
    """
    # Cari semua order member yang berstatus paid
    paid_orders = db.query(Order).filter(
        Order.user_id == current_user.id,
        Order.status == OrderStatus.paid
    ).all()
    
    my_tickets = []
    for order in paid_orders:
        for item in order.items:
            # Query data event dan ticket type secara eksplisit untuk response
            event = order.event
            ticket_type = item.ticket_type
            
            my_tickets.append({
                "id": item.id,
                "ticket_code": item.ticket_code,
                "is_used": item.is_used,
                "used_at": item.used_at,
                "order_code": order.order_code,
                "event_title": event.title if event else "Unknown Event",
                "event_date": event.event_date if event else datetime.utcnow(),
                "event_location": event.location if event else "Unknown Location",
                "event_banner_url": event.banner_url if event else None,
                "ticket_type_name": ticket_type.name if ticket_type else "Unknown Type"
            })
            
    return my_tickets


@router.get("/{order_id}", response_model=OrderResponse)
def get_my_order_detail(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order tidak ditemukan.")
    return order



@router.post("/callback", status_code=status.HTTP_200_OK)
async def midtrans_callback(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Callback webhook dari Midtrans untuk mengupdate status pembayaran order secara otomatis
    """
    from app.services.midtrans_service import MidtransService
    payload = await request.json()
    
    midtrans = MidtransService()
    # 1. Validasi keaslian signature key dari Midtrans
    if not midtrans.verify_notification(payload):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Signature key tidak valid.")
        
    order_id = payload.get('order_id')  # Di database kita, order_code disimpan di order_id payload
    transaction_status = payload.get('transaction_status')
    fraud_status = payload.get('fraud_status')
    
    # Cari order di DB berdasarkan order_code
    order = db.query(Order).filter(Order.order_code == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order tidak ditemukan.")
        
    # Logika status pembayaran
    new_status = None
    
    if transaction_status == 'capture':
        if fraud_status == 'accept':
            new_status = OrderStatus.paid
    elif transaction_status == 'settlement':
        new_status = OrderStatus.paid
    elif transaction_status in ['cancel', 'deny', 'expire']:
        new_status = OrderStatus.cancelled
    elif transaction_status == 'pending':
        new_status = OrderStatus.pending
    elif transaction_status == 'refund':
        new_status = OrderStatus.refunded
        
    if new_status and order.status != new_status:
        # Jika order dibatalkan/expired, kembalikan kuota tiket
        if new_status == OrderStatus.cancelled:
            # Cari item-item yang terkait order ini
            for item in order.items:
                ticket_type = db.query(TicketType).filter(TicketType.id == item.ticket_type_id).first()
                if ticket_type:
                    # Kurangi tiket yang terjual karena dibatalkan
                    ticket_type.sold = max(0, ticket_type.sold - 1)
                    
        order.status = new_status
        db.commit()
        
    return {"status": "success", "message": f"Status order {order_id} diperbarui menjadi {new_status}"}

