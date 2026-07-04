"""
Seed script: buat akun admin pertama
Jalankan: venv/bin/python seed_admin.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole

db = SessionLocal()

# Cek apakah admin sudah ada
existing = db.query(User).filter(User.email == "admin@ticketing.local").first()
if existing:
    print("Admin sudah ada:", existing.email)
    db.close()
    sys.exit(0)

admin = User(
    name="Super Admin",
    email="admin@ticketing.local",
    password=hash_password("Admin@1234"),
    role=UserRole.admin,
    is_active=True,
)
db.add(admin)
db.commit()
db.refresh(admin)
print(f"✅ Admin berhasil dibuat!")
print(f"   Email    : admin@ticketing.local")
print(f"   Password : Admin@1234")
print(f"   ID       : {admin.id}")
db.close()
