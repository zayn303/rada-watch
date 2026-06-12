from pydantic import BaseModel
from typing import Optional


class MPDocument(BaseModel):
    mp_id: str
    name: Optional[str] = None
    faction: Optional[str] = None
    district: Optional[str] = None
    photo_url: Optional[str] = None
    region: Optional[str] = None
