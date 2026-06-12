from pydantic import BaseModel
from typing import Optional


class PromiseDocument(BaseModel):
    promise_id: str
    mp_id: Optional[str] = None
    party: Optional[str] = None
    text: str
    source_url: Optional[str] = None
    source_date: Optional[str] = None
    topic: Optional[str] = None
