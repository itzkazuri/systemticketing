import uuid
import io
from fastapi import UploadFile, HTTPException
from minio import Minio
from minio.error import S3Error
from app.core.config import settings


class StorageService:
    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self._ensure_bucket()

    def _ensure_bucket(self):
        try:
            if not self.client.bucket_exists(settings.MINIO_BUCKET):
                self.client.make_bucket(settings.MINIO_BUCKET)
                # Set bucket policy public-read agar URL bisa diakses langsung
                policy = f'''{{
                    "Version":"2012-10-17",
                    "Statement":[{{
                        "Effect":"Allow",
                        "Principal":"*",
                        "Action":["s3:GetObject"],
                        "Resource":["arn:aws:s3:::{settings.MINIO_BUCKET}/*"]
                    }}]
                }}'''
                self.client.set_bucket_policy(settings.MINIO_BUCKET, policy)
        except S3Error as e:
            print(f"[MinIO] Error saat cek/buat bucket: {e}")

    async def upload_image(self, file: UploadFile, folder: str = "uploads") -> str:
        allowed = {"image/jpeg", "image/png", "image/webp", "image/gif"}
        if file.content_type not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Format file tidak didukung: {file.content_type}. Gunakan JPEG, PNG, WebP, atau GIF.",
            )

        ext = file.filename.split(".")[-1].lower()
        filename = f"{folder}/{uuid.uuid4().hex}.{ext}"

        content = await file.read()
        self.client.put_object(
            settings.MINIO_BUCKET,
            filename,
            io.BytesIO(content),
            length=len(content),
            content_type=file.content_type,
        )

        protocol = "https" if settings.MINIO_SECURE else "http"
        return f"{protocol}://{settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET}/{filename}"

    def delete_file(self, object_name: str):
        try:
            self.client.remove_object(settings.MINIO_BUCKET, object_name)
        except S3Error as e:
            print(f"[MinIO] Gagal hapus file {object_name}: {e}")
