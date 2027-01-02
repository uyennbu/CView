import uuid
from datetime import datetime, timezone
import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException, status

from app.core.config import settings

s3_client = boto3.client(
    "s3",
    endpoint_url=settings.MINIO_ENDPOINT,
    aws_access_key_id=settings.MINIO_ACCESS_KEY,
    aws_secret_access_key=settings.MINIO_SECRET_KEY,
    config=Config(signature_version="s3v4"),
    region_name=settings.MINIO_REGION,
)


def ensure_bucket_exists() -> None:
    """Kiểm tra bucket MinIO/S3; tạo mới nếu chưa tồn tại."""
    bucket = settings.MINIO_BUCKET
    try:
        s3_client.head_bucket(Bucket=bucket)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("404", "NoSuchBucket", "NotFound"):
            create_params = {"Bucket": bucket}
            if settings.MINIO_REGION and settings.MINIO_REGION != "us-east-1":
                create_params["CreateBucketConfiguration"] = {
                    "LocationConstraint": settings.MINIO_REGION
                }
            s3_client.create_bucket(**create_params)
        else:
            raise


def build_pdf_key(doc_id: uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    return f"{now:%Y/%m}/{doc_id}.pdf"


def _normalize_object_key(object_key: str) -> str:
    key = (object_key or "").strip().lstrip("/")
    if not key or ".." in key.split("/"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy file PDF gốc của CV trên MinIO.",
        )
    return key


def upload_pdf_to_minio(object_key: str, data: bytes, original_name: str) -> None:
    key = _normalize_object_key(object_key)
    # Metadata S3 chỉ nhận ASCII an toàn; tránh lỗi encode nếu tên file có dấu tiếng Việt
    ascii_name = original_name.encode("ascii", "ignore").decode("ascii") or "document.pdf"
    put_kwargs = {
        "Bucket": settings.MINIO_BUCKET,
        "Key": key,
        "Body": data,
        "ContentType": "application/pdf",
        "Metadata": {"original_name": ascii_name[:255]},
    }
    try:
        s3_client.put_object(**put_kwargs)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("NoSuchBucket", "404", "NotFound"):
            ensure_bucket_exists()
            s3_client.put_object(**put_kwargs)
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Không thể lưu file CV lên MinIO.",
            ) from exc
    except BotoCoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không thể kết nối tới dịch vụ lưu trữ MinIO.",
        ) from exc


def read_pdf_from_minio(object_key: str) -> bytes:
    key = _normalize_object_key(object_key)
    try:
        response = s3_client.get_object(Bucket=settings.MINIO_BUCKET, Key=key)
        body = response["Body"]
        try:
            return body.read()
        finally:
            body.close()
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("404", "NoSuchKey", "NoSuchBucket", "NotFound"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy file PDF gốc của CV trên MinIO.",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không thể đọc file CV từ MinIO.",
        ) from exc
    except BotoCoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không thể kết nối tới dịch vụ lưu trữ MinIO.",
        ) from exc


def delete_pdf_from_minio(object_key: str) -> None:
    key = (object_key or "").strip().lstrip("/")
    if not key or ".." in key.split("/"):
        return
    try:
        s3_client.delete_object(Bucket=settings.MINIO_BUCKET, Key=key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("404", "NoSuchKey", "NoSuchBucket", "NotFound"):
            return
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không thể xóa file CV trên MinIO.",
        ) from exc
    except BotoCoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không thể kết nối tới dịch vụ lưu trữ MinIO.",
        ) from exc


def generate_download_url(object_key: str, filename: str) -> str:
    safe_name = filename.replace('"', "_").replace("/", "_").replace("\\", "_")
    expires_in = getattr(settings, "MINIO_PRESIGNED_EXPIRES_IN", getattr(settings, "PRESIGNED_EXPIRES_IN", 120))
    return s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.MINIO_BUCKET,
            "Key": object_key,
            "ResponseContentType": "application/pdf",
            "ResponseContentDisposition": f'attachment; filename="{safe_name}"',
        },
        ExpiresIn=expires_in,
    )