from pydantic import BaseModel, ConfigDict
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

    model_config = ConfigDict(from_attributes=True)
