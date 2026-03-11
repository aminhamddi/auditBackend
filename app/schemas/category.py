from pydantic import BaseModel
from typing import Optional

class CategoryCreate(BaseModel):
    nom: str
    poids_total: int
    ordre_affichage: Optional[int] = None

class CategoryUpdate(BaseModel):
    nom: Optional[str] = None
    poids_total: Optional[int] = None
    ordre_affichage: Optional[int] = None

class CategoryResponse(CategoryCreate):
    id: int

    class Config:
        from_attributes = True