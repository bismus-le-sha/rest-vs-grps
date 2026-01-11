"""
Pydantic модели для REST API.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class TermBase(BaseModel):
    """Базовая модель термина."""
    name: str = Field(..., min_length=1, max_length=200, description="Название термина")
    definition: str = Field(..., min_length=1, max_length=2000, description="Определение")
    category: str = Field(..., min_length=1, max_length=100, description="Категория")


class TermCreate(TermBase):
    """Модель для создания термина."""
    pass


class TermResponse(TermBase):
    """Модель ответа с термином."""
    id: str
    created_at: str
    
    class Config:
        from_attributes = True


class TermListResponse(BaseModel):
    """Модель ответа со списком терминов."""
    items: List[TermResponse]
    total: int
    limit: int
    offset: int


class SearchRequest(BaseModel):
    """Модель запроса поиска."""
    query: str = Field(..., min_length=1, max_length=200, description="Поисковый запрос")
    limit: int = Field(default=50, ge=1, le=100, description="Максимум результатов")


class SearchResponse(BaseModel):
    """Модель ответа поиска."""
    items: List[TermResponse]
    query: str
    count: int


class HealthResponse(BaseModel):
    """Модель ответа health check."""
    status: str
    terms_count: int
    service: str = "rest"
