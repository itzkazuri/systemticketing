from app.core.config import settings
from app.core.database import Base, engine
from app.api.v1.router import api_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="System Ticketing API",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
async def startup():
    # Buat semua tabel jika belum ada (dev only, production pakai alembic)
    if settings.DEBUG:
        Base.metadata.create_all(bind=engine)


@app.get("/")
def root():
    return {"message": "System Ticketing API", "version": "1.0.0", "env": settings.APP_ENV}
