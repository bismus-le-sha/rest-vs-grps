"""
Общее in-memory хранилище данных для REST и gRPC сервисов.

Допущение: используем dict для хранения данных.
Это устраняет влияние I/O БД на результаты тестирования,
позволяя измерить чистую разницу между протоколами.
"""

import threading
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import uuid


@dataclass
class Term:
    """Модель термина глоссария."""
    id: str
    name: str
    definition: str
    category: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "definition": self.definition,
            "category": self.category,
            "created_at": self.created_at
        }


class GlossaryStore:
    """
    Thread-safe in-memory хранилище глоссария.
    
    Операции:
    - get_term(id): O(1) — лёгкая операция
    - search_terms(query): O(n) — тяжёлая операция (полнотекстовый поиск)
    - add_term(term): O(1) — запись
    - list_terms(limit, offset): O(n) — пагинация
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._data: Dict[str, Term] = {}
        self._data_lock = threading.RLock()
        self._initialized = True
        self._populate_initial_data()
    
    def _populate_initial_data(self):
        """Предзаполнение ~1000 терминами для реалистичного тестирования."""
        categories = ["programming", "networking", "databases", "security", "devops"]
        
        sample_terms = [
            ("API", "Application Programming Interface - набор методов взаимодействия между программами"),
            ("REST", "Representational State Transfer - архитектурный стиль веб-сервисов"),
            ("gRPC", "Google Remote Procedure Call - высокопроизводительный RPC фреймворк"),
            ("HTTP", "HyperText Transfer Protocol - протокол передачи гипертекста"),
            ("TCP", "Transmission Control Protocol - протокол управления передачей"),
            ("JSON", "JavaScript Object Notation - текстовый формат обмена данными"),
            ("Protobuf", "Protocol Buffers - бинарный формат сериализации от Google"),
            ("Latency", "Задержка - время между запросом и ответом"),
            ("Throughput", "Пропускная способность - количество операций в единицу времени"),
            ("Load Balancer", "Балансировщик нагрузки - распределяет запросы между серверами"),
        ]
        
        # Базовые термины
        for i, (name, definition) in enumerate(sample_terms):
            term_id = f"term-{i:04d}"
            category = categories[i % len(categories)]
            self._data[term_id] = Term(
                id=term_id,
                name=name,
                definition=definition,
                category=category
            )
        
        # Генерируем дополнительные термины до ~1000
        tech_prefixes = ["Micro", "Distributed", "Cloud", "Edge", "Async", "Sync", "Multi", "Single"]
        tech_suffixes = ["Service", "System", "Architecture", "Pattern", "Protocol", "Framework", "Engine", "Cache"]
        
        for i in range(len(sample_terms), 1000):
            prefix = tech_prefixes[i % len(tech_prefixes)]
            suffix = tech_suffixes[(i // len(tech_prefixes)) % len(tech_suffixes)]
            name = f"{prefix}{suffix}-{i}"
            
            term_id = f"term-{i:04d}"
            self._data[term_id] = Term(
                id=term_id,
                name=name,
                definition=f"Определение для {name}. Это технический термин #{i} в глоссарии.",
                category=categories[i % len(categories)]
            )
    
    def get_term(self, term_id: str) -> Optional[Term]:
        """
        Получение термина по ID.
        Сложность: O(1)
        Характер операции: лёгкая (lookup в dict)
        """
        with self._data_lock:
            return self._data.get(term_id)
    
    def search_terms(self, query: str, limit: int = 50) -> List[Term]:
        """
        Полнотекстовый поиск по терминам.
        Сложность: O(n) где n — количество терминов
        Характер операции: тяжёлая (итерация + string matching)
        """
        query_lower = query.lower()
        results = []
        
        with self._data_lock:
            for term in self._data.values():
                if (query_lower in term.name.lower() or 
                    query_lower in term.definition.lower()):
                    results.append(term)
                    if len(results) >= limit:
                        break
        
        return results
    
    def add_term(self, name: str, definition: str, category: str) -> Term:
        """
        Добавление нового термина.
        Сложность: O(1)
        Характер операции: запись
        """
        term_id = str(uuid.uuid4())
        term = Term(
            id=term_id,
            name=name,
            definition=definition,
            category=category
        )
        
        with self._data_lock:
            self._data[term_id] = term
        
        return term
    
    def list_terms(self, limit: int = 20, offset: int = 0) -> List[Term]:
        """
        Получение списка терминов с пагинацией.
        Сложность: O(n) для сортировки
        """
        with self._data_lock:
            all_terms = list(self._data.values())
            return all_terms[offset:offset + limit]
    
    def count(self) -> int:
        """Количество терминов в хранилище."""
        with self._data_lock:
            return len(self._data)
    
    def get_random_id(self) -> str:
        """Получить случайный ID для тестирования."""
        import random
        with self._data_lock:
            if self._data:
                return random.choice(list(self._data.keys()))
            return ""


# Singleton instance
store = GlossaryStore()
