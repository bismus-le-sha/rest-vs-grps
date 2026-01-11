"""
gRPC сервер глоссария терминов.

Методы:
- GetTerm       — получение термина (лёгкая операция, O(1))
- SearchTerms   — поиск терминов (тяжёлая операция, O(n))
- AddTerm       — добавление термина (запись, O(1))
- ListTerms     — список терминов с пагинацией
- Health        — проверка работоспособности

Протокол: HTTP/2
Формат данных: Protocol Buffers
"""

import sys
import os
from concurrent import futures
import grpc

# Добавляем путь к shared модулю
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import glossary_pb2
import glossary_pb2_grpc
from shared.data_store import store


class GlossaryServicer(glossary_pb2_grpc.GlossaryServiceServicer):
    """Реализация gRPC сервиса глоссария."""
    
    def GetTerm(self, request, context):
        """
        Получение термина по ID.
        
        Характеристики операции:
        - Сложность: O(1)
        - Тип: чтение (read)
        - Нагрузка: лёгкая
        """
        term = store.get_term(request.term_id)
        
        if term is None:
            return glossary_pb2.TermResponse(
                found=False,
                error=f"Term {request.term_id} not found"
            )
        
        return glossary_pb2.TermResponse(
            term=glossary_pb2.Term(
                id=term.id,
                name=term.name,
                definition=term.definition,
                category=term.category,
                created_at=term.created_at
            ),
            found=True
        )
    
    def SearchTerms(self, request, context):
        """
        Полнотекстовый поиск терминов.
        
        Характеристики операции:
        - Сложность: O(n)
        - Тип: чтение с вычислениями
        - Нагрузка: тяжёлая (итерация по всем терминам)
        """
        limit = request.limit if request.limit > 0 else 50
        limit = min(limit, 100)  # Ограничение максимума
        
        results = store.search_terms(request.query, limit)
        
        items = [
            glossary_pb2.Term(
                id=t.id,
                name=t.name,
                definition=t.definition,
                category=t.category,
                created_at=t.created_at
            ) for t in results
        ]
        
        return glossary_pb2.SearchTermsResponse(
            items=items,
            query=request.query,
            count=len(items)
        )
    
    def AddTerm(self, request, context):
        """
        Добавление нового термина.
        
        Характеристики операции:
        - Сложность: O(1)
        - Тип: запись (write)
        - Нагрузка: лёгкая
        """
        new_term = store.add_term(
            name=request.name,
            definition=request.definition,
            category=request.category
        )
        
        return glossary_pb2.TermResponse(
            term=glossary_pb2.Term(
                id=new_term.id,
                name=new_term.name,
                definition=new_term.definition,
                category=new_term.category,
                created_at=new_term.created_at
            ),
            found=True
        )
    
    def ListTerms(self, request, context):
        """
        Получение списка терминов с пагинацией.
        
        Характеристики операции:
        - Сложность: O(limit)
        - Тип: чтение
        - Нагрузка: средняя
        """
        limit = request.limit if request.limit > 0 else 20
        limit = min(limit, 100)
        offset = max(request.offset, 0)
        
        terms = store.list_terms(limit=limit, offset=offset)
        
        items = [
            glossary_pb2.Term(
                id=t.id,
                name=t.name,
                definition=t.definition,
                category=t.category,
                created_at=t.created_at
            ) for t in terms
        ]
        
        return glossary_pb2.ListTermsResponse(
            items=items,
            total=store.count(),
            limit=limit,
            offset=offset
        )
    
    def Health(self, request, context):
        """Health check."""
        return glossary_pb2.HealthResponse(
            status="healthy",
            terms_count=store.count(),
            service="grpc"
        )


def serve(port: int = 50051, max_workers: int = 10):
    """Запуск gRPC сервера."""
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=max_workers))
    glossary_pb2_grpc.add_GlossaryServiceServicer_to_server(
        GlossaryServicer(), server
    )
    
    server.add_insecure_port(f'[::]:{port}')
    server.start()
    
    print(f"gRPC server started on port {port}")
    print(f"Terms in store: {store.count()}")
    print(f"Max workers: {max_workers}")
    
    server.wait_for_termination()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='gRPC Glossary Server')
    parser.add_argument('--port', type=int, default=50051, help='Port to listen on')
    parser.add_argument('--workers', type=int, default=10, help='Max worker threads')
    
    args = parser.parse_args()
    serve(port=args.port, max_workers=args.workers)
