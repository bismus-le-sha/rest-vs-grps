"""
Locust нагрузочные тесты для gRPC сервиса глоссария.

Особенности реализации:
- Кастомный GrpcUser (Locust не имеет встроенной поддержки gRPC)
- Ручной сбор метрик через events.request
- Переиспользование gRPC канала (connection pooling)

Пользователи:
- GrpcReadUser:  80% чтение, 20% поиск
- GrpcWriteUser: 50% чтение, 30% поиск, 20% запись
- GrpcMixedUser: равномерная нагрузка
"""

import sys
import os
import time
import random
import string
import grpc
from typing import Callable, Any

from locust import User, task, between, constant, events
from locust.exception import LocustError

# Добавляем путь к сгенерированным proto файлам
GRPC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'services', 'grpc'))
sys.path.insert(0, GRPC_DIR)

import glossary_pb2
import glossary_pb2_grpc


# Конфигурация
GRPC_HOST = os.getenv("GRPC_HOST", "localhost")
GRPC_PORT = int(os.getenv("GRPC_PORT", "50051"))
TERM_IDS = [f"term-{i:04d}" for i in range(1000)]
SEARCH_QUERIES = ["API", "Service", "Protocol", "System", "Data", "Cloud", "Micro", "Async"]
CATEGORIES = ["programming", "networking", "databases", "security", "devops"]


def random_string(length: int = 10) -> str:
    """Генерация случайной строки."""
    return ''.join(random.choices(string.ascii_lowercase, k=length))


class GrpcClient:
    """
    Обёртка над gRPC клиентом для интеграции с Locust.
    
    Особенности:
    - Автоматический сбор метрик (время, успех/ошибка)
    - Переиспользование канала
    - Retry логика (опционально)
    """
    
    def __init__(self, host: str, port: int, user: User):
        self.host = host
        self.port = port
        self.user = user
        self._channel = None
        self._stub = None
    
    @property
    def channel(self) -> grpc.Channel:
        """Lazy-инициализация gRPC канала."""
        if self._channel is None:
            # Настройки канала для оптимальной производительности
            options = [
                ('grpc.keepalive_time_ms', 10000),
                ('grpc.keepalive_timeout_ms', 5000),
                ('grpc.keepalive_permit_without_calls', True),
                ('grpc.http2.max_pings_without_data', 0),
                ('grpc.http2.min_ping_interval_without_data_ms', 5000),
            ]
            self._channel = grpc.insecure_channel(
                f'{self.host}:{self.port}',
                options=options
            )
        return self._channel
    
    @property
    def stub(self) -> glossary_pb2_grpc.GlossaryServiceStub:
        """Lazy-инициализация gRPC stub."""
        if self._stub is None:
            self._stub = glossary_pb2_grpc.GlossaryServiceStub(self.channel)
        return self._stub
    
    def _fire_request(
        self,
        request_type: str,
        name: str,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Выполнение gRPC вызова с отправкой метрик в Locust.
        
        Args:
            request_type: Тип запроса (grpc)
            name: Имя операции для группировки в статистике
            func: gRPC метод для вызова
            *args, **kwargs: Аргументы метода
        
        Returns:
            Результат gRPC вызова
        """
        start_time = time.perf_counter()
        exception = None
        response = None
        response_length = 0
        
        try:
            response = func(*args, **kwargs)
            # Оценка размера ответа (для protobuf)
            response_length = response.ByteSize() if hasattr(response, 'ByteSize') else 0
        except grpc.RpcError as e:
            exception = e
        except Exception as e:
            exception = e
        
        total_time = (time.perf_counter() - start_time) * 1000  # В миллисекундах
        
        # Отправка метрик в Locust
        if exception:
            events.request.fire(
                request_type=request_type,
                name=name,
                response_time=total_time,
                response_length=0,
                exception=exception,
                context=self.user.context()
            )
        else:
            events.request.fire(
                request_type=request_type,
                name=name,
                response_time=total_time,
                response_length=response_length,
                exception=None,
                context=self.user.context()
            )
        
        if exception:
            raise exception
        
        return response
    
    def get_term(self, term_id: str):
        """Получение термина по ID."""
        request = glossary_pb2.GetTermRequest(term_id=term_id)
        return self._fire_request(
            "grpc",
            "GetTerm",
            self.stub.GetTerm,
            request
        )
    
    def search_terms(self, query: str, limit: int = 50):
        """Поиск терминов."""
        request = glossary_pb2.SearchTermsRequest(query=query, limit=limit)
        return self._fire_request(
            "grpc",
            "SearchTerms",
            self.stub.SearchTerms,
            request
        )
    
    def add_term(self, name: str, definition: str, category: str):
        """Добавление термина."""
        request = glossary_pb2.AddTermRequest(
            name=name,
            definition=definition,
            category=category
        )
        return self._fire_request(
            "grpc",
            "AddTerm",
            self.stub.AddTerm,
            request
        )
    
    def list_terms(self, limit: int = 20, offset: int = 0):
        """Список терминов."""
        request = glossary_pb2.ListTermsRequest(limit=limit, offset=offset)
        return self._fire_request(
            "grpc",
            "ListTerms",
            self.stub.ListTerms,
            request
        )
    
    def health(self):
        """Health check."""
        request = glossary_pb2.HealthRequest()
        return self._fire_request(
            "grpc",
            "Health",
            self.stub.Health,
            request
        )
    
    def close(self):
        """Закрытие канала."""
        if self._channel:
            self._channel.close()
            self._channel = None
            self._stub = None


class GrpcUser(User):
    """
    Базовый класс для gRPC пользователей Locust.
    
    Наследники должны реализовать @task методы.
    """
    
    abstract = True
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = GrpcClient(GRPC_HOST, GRPC_PORT, self)
    
    def on_stop(self):
        """Cleanup при остановке пользователя."""
        self.client.close()


class GrpcReadUser(GrpcUser):
    """
    Пользователь-читатель gRPC.
    
    Поведение:
    - 80% получение термина (лёгкая операция)
    - 20% поиск терминов (тяжёлая операция)
    """
    
    wait_time = between(0.5, 1.5)
    weight = 3
    
    @task(8)
    def get_term(self):
        """Получение термина по ID — O(1)."""
        term_id = random.choice(TERM_IDS)
        try:
            self.client.get_term(term_id)
        except grpc.RpcError:
            pass  # Ошибка уже зарегистрирована в _fire_request
    
    @task(2)
    def search_terms(self):
        """Поиск терминов — O(n)."""
        query = random.choice(SEARCH_QUERIES)
        try:
            self.client.search_terms(query, limit=20)
        except grpc.RpcError:
            pass


class GrpcWriteUser(GrpcUser):
    """
    Активный пользователь gRPC с записью.
    
    Поведение:
    - 50% получение термина
    - 30% поиск терминов
    - 20% добавление терминов
    """
    
    wait_time = between(1, 2)
    weight = 1
    
    @task(5)
    def get_term(self):
        """Получение термина."""
        term_id = random.choice(TERM_IDS)
        try:
            self.client.get_term(term_id)
        except grpc.RpcError:
            pass
    
    @task(3)
    def search_terms(self):
        """Поиск терминов."""
        query = random.choice(SEARCH_QUERIES)
        try:
            self.client.search_terms(query, limit=20)
        except grpc.RpcError:
            pass
    
    @task(2)
    def add_term(self):
        """Добавление термина."""
        try:
            self.client.add_term(
                name=f"LoadTest-{random_string(8)}",
                definition=f"Тестовый термин gRPC {random_string(20)}",
                category=random.choice(CATEGORIES)
            )
        except grpc.RpcError:
            pass


class GrpcMixedUser(GrpcUser):
    """
    Смешанный пользователь gRPC.
    
    Поведение:
    - 40% получение термина
    - 30% поиск
    - 20% список терминов
    - 10% добавление
    """
    
    wait_time = between(0.5, 1)
    weight = 2
    
    @task(4)
    def get_term(self):
        """Получение термина."""
        term_id = random.choice(TERM_IDS)
        try:
            self.client.get_term(term_id)
        except grpc.RpcError:
            pass
    
    @task(3)
    def search_terms(self):
        """Поиск терминов."""
        query = random.choice(SEARCH_QUERIES)
        try:
            self.client.search_terms(query, limit=50)
        except grpc.RpcError:
            pass
    
    @task(2)
    def list_terms(self):
        """Список терминов."""
        offset = random.randint(0, 900)
        try:
            self.client.list_terms(limit=20, offset=offset)
        except grpc.RpcError:
            pass
    
    @task(1)
    def add_term(self):
        """Добавление термина."""
        try:
            self.client.add_term(
                name=f"LoadTest-{random_string(8)}",
                definition=f"Тестовый термин {random_string(20)}",
                category=random.choice(CATEGORIES)
            )
        except grpc.RpcError:
            pass


class GrpcHealthCheck(GrpcUser):
    """
    Минимальный пользователь для sanity check.
    """
    
    wait_time = constant(1)
    weight = 1
    
    @task
    def health_check(self):
        """Health check."""
        try:
            self.client.health()
        except grpc.RpcError:
            pass


# =============================================================================
# Event handlers
# =============================================================================

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Вызывается при старте теста."""
    print("=" * 60)
    print("gRPC Load Test Started")
    print(f"Target: {GRPC_HOST}:{GRPC_PORT}")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Вызывается при остановке теста."""
    print("=" * 60)
    print("gRPC Load Test Completed")
    print("=" * 60)


# =============================================================================
# Конфигурации запуска
# =============================================================================

"""
Примеры запуска:

1. Sanity check (с UI):
   locust -f grpc_locustfile.py

2. Normal load (headless):
   locust -f grpc_locustfile.py \
          --users 100 --spawn-rate 10 --run-time 2m \
          --headless --csv=results/grpc_normal

3. Stress test:
   locust -f grpc_locustfile.py \
          --users 500 --spawn-rate 50 --run-time 3m \
          --headless --csv=results/grpc_stress

4. Soak test:
   locust -f grpc_locustfile.py \
          --users 100 --spawn-rate 5 --run-time 10m \
          --headless --csv=results/grpc_soak

Переменные окружения:
   GRPC_HOST=localhost
   GRPC_PORT=50051
"""
