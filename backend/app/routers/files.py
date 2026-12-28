
from fastapi import APIRouter, UploadFile, File, HTTPException
from minio.error import S3Error
from app.core.minio_client import minio_client, MINIO_BUCKET
from uuid import uuid4
from pathlib import Path
import io

router = APIRouter(prefix="/files", tags=["Files"])

@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    # Check extension
    if Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(400, "Only PDF files are allowed")

    # Read file
    content = await file.read()

    # Check PDF signature
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "Invalid PDF file")

    # Limit file size: 10MB
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "File too large")

    # Generate unique object name
    object_name = f"{uuid4().hex}.pdf"

    try:
        minio_client.put_object(
            bucket_name=MINIO_BUCKET,
            object_name=object_name,
            data=io.BytesIO(content),
            length=len(content),
            content_type="application/pdf"
        )

        return {
            "message": "Upload successful",
            "filename": file.filename,
            "object_key": object_name
        }

    except S3Error:
        raise HTTPException(500, "Could not upload file")

from fastapi.responses import StreamingResponse

@router.get("/download/{object_name}")
def download_pdf(object_name: str):
    try:
        response = minio_client.get_object(
            MINIO_BUCKET,
            object_name
        )

        return StreamingResponse(
            response,
            media_type="application/pdf",
            headers={
                "Content-Disposition": 'attachment; filename="document.pdf"'
            }
        )

    except S3Error:
        raise HTTPException(404, "File not found")
