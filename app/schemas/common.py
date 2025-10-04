from typing import Optional, Generic, TypeVar, List, Any
from pydantic import BaseModel, Field
from datetime import datetime

T = TypeVar('T')


class PaginationParams(BaseModel):
    """Paramètres de pagination"""
    limit: int = Field(default=20, ge=1, le=100, description="Nombre d'éléments par page")
    offset: int = Field(default=0, ge=0, description="Offset pour la pagination")
    
    def to_dict(self) -> dict:
        return {"limit": self.limit, "offset": self.offset}


class PaginatedResponse(BaseModel, Generic[T]):
    """Réponse paginée"""
    items: List[T]
    total: int
    limit: int
    offset: int
    has_next: bool
    has_prev: bool
    
    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        limit: int,
        offset: int
    ) -> "PaginatedResponse[T]":
        return cls(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
            has_next=offset + limit < total,
            has_prev=offset > 0
        )


class ErrorResponse(BaseModel):
    """Réponse d'erreur standardisée"""
    code: str
    message: str
    details: Optional[dict] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SuccessResponse(BaseModel):
    """Réponse de succès standardisée"""
    success: bool = True
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HealthResponse(BaseModel):
    """Réponse de health check"""
    status: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str
    database: str
    redis: str
    services: dict
