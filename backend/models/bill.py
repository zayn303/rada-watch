from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class BillDocument(BaseModel):
    bill_id: str
    title: Optional[str] = None
    date: Optional[str] = None
    full_text: Optional[str] = None
    text_url: Optional[str] = None
    summary: Optional[str] = None
    topics: Optional[list[str]] = None
    summary_model: Optional[str] = None
    summary_at: Optional[datetime] = None
    scrape_error: Optional[str] = None
