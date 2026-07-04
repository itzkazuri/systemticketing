import hashlib
import midtransclient
from app.core.config import settings


class MidtransService:
    def __init__(self):
        # Inisialisasi SDK Midtrans
        self.snap = midtransclient.Snap(
            is_production=settings.MIDTRANS_IS_PRODUCTION,
            server_key=settings.MIDTRANS_SERVER_KEY,
            client_key=settings.MIDTRANS_CLIENT_KEY
        )

    def create_snap_transaction(self, order, user, items_details: list) -> dict:
        """
        Membuat transaksi baru di Midtrans Snap dan mengembalikan Snap Token & Redirect URL
        """
        # Konfigurasi data transaksi
        transaction_details = {
            'order_id': order.order_code,
            'gross_amount': int(order.total_price)
        }

        # Konfigurasi data pelanggan
        customer_details = {
            'first_name': user.name,
            'email': user.email
        }

        # Payload lengkap
        param = {
            'transaction_details': transaction_details,
            'item_details': items_details,
            'customer_details': customer_details,
            # Link callback redirect ke frontend setelah pembayaran selesai/pending
            'callbacks': {
                'finish': f"http://localhost:5173/orders/{order.id}"
            }
        }

        try:
            transaction = self.snap.create_transaction(param)
            return {
                "token": transaction['token'],
                "redirect_url": transaction['redirect_url']
            }
        except Exception as e:
            print(f"[Midtrans] Gagal membuat transaksi: {e}")
            raise Exception("Gagal inisialisasi pembayaran dengan Midtrans.")

    def verify_notification(self, data: dict) -> bool:
        """
        Memvalidasi notification payload dari Midtrans menggunakan signature key
        Signature formula: SHA512(order_id + status_code + gross_amount + server_key)
        """
        try:
            order_id = data.get('order_id')
            status_code = data.get('status_code')
            gross_amount = data.get('gross_amount')
            signature_key = data.get('signature_key')

            if not all([order_id, status_code, gross_amount, signature_key]):
                return False

            # Buat hash lokal
            payload = f"{order_id}{status_code}{gross_amount}{settings.MIDTRANS_SERVER_KEY}"
            local_signature = hashlib.sha512(payload.encode('utf-8')).hexdigest()

            return local_signature == signature_key
        except Exception as e:
            print(f"[Midtrans] Error verifikasi notifikasi: {e}")
            return False
