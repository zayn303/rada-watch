from pydantic import BaseModel
from typing import Optional
from enum import Enum


class VoteChoice(str, Enum):
    yes = "yes"
    no = "no"
    abstain = "abstain"
    absent = "absent"


class VoteDocument(BaseModel):
    vote_id: str
    bill_id: Optional[str] = None
    mp_id: Optional[str] = None
    mp_name: Optional[str] = None
    faction: Optional[str] = None
    vote: Optional[VoteChoice] = None
    date: Optional[str] = None
