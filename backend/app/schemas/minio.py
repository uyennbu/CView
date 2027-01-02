from datetime import datetime
from uuid import UUID
from pydantic import BaseModel

class PdfUploadResponse(BaseModel):
    id: UUID
    original_name: str
    size_bytes: int
    created_at: datetime

    class Config:
        from_attributes = True

class PdfDownloadResponse(BaseModel):
    id: UUID
    filename: str
    download_url: str
    expires_in: int