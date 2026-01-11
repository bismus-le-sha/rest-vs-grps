"""
REST API сервис глоссария терминов на FastAPI.

Эндпоинты:
- GET  /health           — проверка работоспособности
- GET  /terms/{id}       — получение термина (лёгкая операция, O(1))
- POST /terms/search     — поиск терминов (тяжёлая операция, O(n))
- POST /terms            — добавление термина (запись, O(1))
- GET  /terms            — список терминов с пагинацией

Протокол: HTTP/1.1
Формат данных: JSON
"""

import sys
import os

# Добавляем путь к shared модулю
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional

from models import (
    TermCreate, TermResponse, TermListResponse,
    SearchRequest, SearchResponse, HealthResponse
)
from shared.data_store import store


app = FastAPI(
    title="Glossary REST API",
    description="REST сервис глоссария терминов для сравнения с gRPC",
    version="1.0.0"
)


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """
    Health check эндпоинт.
    Используется для проверки работоспособности сервиса.
    """
    return HealthResponse(
        status="healthy",
        terms_count=store.count(),
        service="rest"
    )


@app.get("/terms/{term_id}", response_model=TermResponse, tags=["Terms"])
async def get_term(term_id: str):
    """
    Получение термина по ID.
    
    Характеристики операции:
    - Сложность: O(1)
    - Тип: чтение (read)
    - Нагрузка: лёгкая
    """
    term = store.get_term(term_id)
    if term is None:
        raise HTTPException(status_code=404, detail=f"Term {term_id} not found")
    
    return TermResponse(
        id=term.id,
        name=term.name,
        definition=term.definition,
        category=term.category,
        created_at=term.created_at
    )


@app.post("/terms/search", response_model=SearchResponse, tags=["Terms"])
async def search_terms(request: SearchRequest):
    """
    Полнотекстовый поиск терминов.
    
    Характеристики операции:
    - Сложность: O(n)
    - Тип: чтение с вычислениями
    - Нагрузка: тяжёлая (итерация по всем терминам)
    """
    results = store.search_terms(request.query, request.limit)
    
    return SearchResponse(
        items=[
            TermResponse(
                id=t.id,
                name=t.name,
                definition=t.definition,
                category=t.category,
                created_at=t.created_at
            ) for t in results
        ],
        query=request.query,
        count=len(results)
    )


@app.post("/terms", response_model=TermResponse, status_code=201, tags=["Terms"])
async def add_term(term: TermCreate):
    """
    Добавление нового термина.
    
    Характеристики операции:
    - Сложность: O(1)
    - Тип: запись (write)
    - Нагрузка: лёгкая
    """
    new_term = store.add_term(
        name=term.name,
        definition=term.definition,
        category=term.category
    )
    
    return TermResponse(
        id=new_term.id,
        name=new_term.name,
        definition=new_term.definition,
        category=new_term.category,
        created_at=new_term.created_at
    )


@app.get("/terms", response_model=TermListResponse, tags=["Terms"])
async def list_terms(
    limit: int = Query(default=20, ge=1, le=100, description="Количество записей"),
    offset: int = Query(default=0, ge=0, description="Смещение")
):
    """
    Получение списка терминов с пагинацией.
    
    Характеристики операции:
    - Сложность: O(limit)
    - Тип: чтение
    - Нагрузка: средняя
    """
    terms = store.list_terms(limit=limit, offset=offset)
    
    return TermListResponse(
        items=[
            TermResponse(
                id=t.id,
                name=t.name,
                definition=t.definition,
                category=t.category,
                created_at=t.created_at
            ) for t in terms
        ],
        total=store.count(),
        limit=limit,
        offset=offset
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
