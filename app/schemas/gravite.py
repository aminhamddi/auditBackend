from pydantic import BaseModel, ConfigDict
from typing import List, Optional


class GraviteCreate(BaseModel):
    niveau: int
    nom: str
    poids: int
    notes_autorisees: List[int]


class GraviteUpdate(BaseModel):
    niveau: Optional[int] = None
    nom: Optional[str] = None
    poids: Optional[int] = None
    notes_autorisees: Optional[List[int]] = None


class GraviteResponse(GraviteCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)
