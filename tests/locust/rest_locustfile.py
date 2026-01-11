"""
Locust нагрузочные тесты для REST API сервиса глоссария.

Пользователи:
- GlossaryReadUser:  80% чтение, 20% поиск (типичный читатель)
- GlossaryWriteUser: 50% чтение, 30% поиск, 20% запись (активный пользователь)
- GlossaryMixedUser: равномерная нагрузка на все операции

Сценарии нагрузки:
1. Sanity check:  10 users,  1/s spawn, 30s  — проверка работоспособности
2. Normal load:  100 users, 10/s spawn, 2min — рабочая нагрузка
3. Stress test:  500 users, 50/s spawn, 3min — поиск точки деградации
4. Soak test:    100 users,  5/s spawn, 10min — стабильность под нагрузкой
"""

import random
import string
from locust import HttpUser, task, between, constant, events
from locust.runners import MasterRunner


# Конфигурация
TERM_IDS = [f"term-{i:04d}" for i in range(1000)]  # Известные ID терминов
SEARCH_QUERIES = ["API", "Service", "Protocol", "System", "Data", "Cloud", "Micro", "Async"]
CATEGORIES = ["programming", "networking", "databases", "security", "devops"]


def random_string(length: int = 10) -> str:
    """Генерация случайной строки для создания терминов."""
    return ''.join(random.choices(string.ascii_lowercase, k=length))


class GlossaryReadUser(HttpUser):
    """
    Пользователь-читатель.
    
    Поведение:
    - 80% запросов: получение термина по ID (лёгкая операция)
    - 20% запросов: поиск терминов (тяжёлая операция)
    
    Моделирует типичного пользователя, который преимущественно
    просматривает глоссарий и иногда ищет термины.
    """
    
    # Пауза между запросами: 0.5-1.5 сек (имитация реального пользователя)
    wait_time = between(0.5, 1.5)
    
    # Вес пользователя (для mixed сценариев)
    weight = 3
    
    @task(8)  # Вес 8 из 10 = 80%
    def get_term(self):
        """Получение термина по ID — лёгкая операция O(1)."""
        term_id = random.choice(TERM_IDS)
        with self.client.get(
            f"/terms/{term_id}",
            name="/terms/[id]",  # Группировка в статистике
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 404:
                # 404 — допустимый результат (термин не найден)
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")
    
    @task(2)  # Вес 2 из 10 = 20%
    def search_terms(self):
        """Поиск терминов — тяжёлая операция O(n)."""
        query = random.choice(SEARCH_QUERIES)
        with self.client.post(
            "/terms/search",
            json={"query": query, "limit": 20},
            name="/terms/search",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Search failed: {response.status_code}")


class GlossaryWriteUser(HttpUser):
    """
    Активный пользователь с записью.
    
    Поведение:
    - 50% запросов: получение термина
    - 30% запросов: поиск терминов
    - 20% запросов: добавление новых терминов
    
    Моделирует редактора глоссария, который активно пополняет базу.
    """
    
    wait_time = between(1, 2)
    weight = 1
    
    @task(5)
    def get_term(self):
        """Получение термина по ID."""
        term_id = random.choice(TERM_IDS)
        self.client.get(f"/terms/{term_id}", name="/terms/[id]")
    
    @task(3)
    def search_terms(self):
        """Поиск терминов."""
        query = random.choice(SEARCH_QUERIES)
        self.client.post(
            "/terms/search",
            json={"query": query, "limit": 20},
            name="/terms/search"
        )
    
    @task(2)
    def add_term(self):
        """Добавление нового термина — операция записи."""
        term_data = {
            "name": f"LoadTest-{random_string(8)}",
            "definition": f"Автоматически сгенерированный термин для нагрузочного тестирования. ID: {random_string(16)}",
            "category": random.choice(CATEGORIES)
        }
        with self.client.post(
            "/terms",
            json=term_data,
            name="/terms [POST]",
            catch_response=True
        ) as response:
            if response.status_code == 201:
                response.success()
            else:
                response.failure(f"Add term failed: {response.status_code}")


class GlossaryMixedUser(HttpUser):
    """
    Смешанный пользователь для равномерной нагрузки.
    
    Поведение:
    - 40% получение термина
    - 30% поиск
    - 20% список терминов
    - 10% добавление
    
    Используется для stress-тестирования всех эндпоинтов.
    """
    
    wait_time = between(0.5, 1)
    weight = 2
    
    @task(4)
    def get_term(self):
        """Получение термина по ID."""
        term_id = random.choice(TERM_IDS)
        self.client.get(f"/terms/{term_id}", name="/terms/[id]")
    
    @task(3)
    def search_terms(self):
        """Поиск терминов."""
        query = random.choice(SEARCH_QUERIES)
        self.client.post(
            "/terms/search",
            json={"query": query, "limit": 50},
            name="/terms/search"
        )
    
    @task(2)
    def list_terms(self):
        """Список терминов с пагинацией."""
        offset = random.randint(0, 900)
        self.client.get(
            f"/terms?limit=20&offset={offset}",
            name="/terms [LIST]"
        )
    
    @task(1)
    def add_term(self):
        """Добавление нового термина."""
        term_data = {
            "name": f"LoadTest-{random_string(8)}",
            "definition": f"Тестовый термин {random_string(20)}",
            "category": random.choice(CATEGORIES)
        }
        self.client.post("/terms", json=term_data, name="/terms [POST]")


class GlossaryHealthCheck(HttpUser):
    """
    Минимальный пользователь для sanity check.
    Только health-check запросы.
    """
    
    wait_time = constant(1)
    weight = 1
    
    @task
    def health_check(self):
        """Проверка работоспособности."""
        self.client.get("/health")


# =============================================================================
# Event handlers для сбора дополнительных метрик
# =============================================================================

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Вызывается при старте теста."""
    print("=" * 60)
    print("REST Load Test Started")
    print(f"Host: {environment.host}")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Вызывается при остановке теста."""
    print("=" * 60)
    print("REST Load Test Completed")
    print("=" * 60)


# =============================================================================
# Конфигурации для разных сценариев (используются с --config)
# =============================================================================

# Сценарий можно запустить:
# locust -f rest_locustfile.py --host=http://localhost:8000 \
#        --users 100 --spawn-rate 10 --run-time 2m \
#        --headless --csv=results/rest_normal

"""
Примеры запуска:

1. Sanity check (с UI):
   locust -f rest_locustfile.py --host=http://localhost:8000

2. Normal load (headless):
   locust -f rest_locustfile.py --host=http://localhost:8000 \
          --users 100 --spawn-rate 10 --run-time 2m \
          --headless --csv=results/rest_normal

3. Stress test:
   locust -f rest_locustfile.py --host=http://localhost:8000 \
          --users 500 --spawn-rate 50 --run-time 3m \
          --headless --csv=results/rest_stress

4. Soak test:
   locust -f rest_locustfile.py --host=http://localhost:8000 \
          --users 100 --spawn-rate 5 --run-time 10m \
          --headless --csv=results/rest_soak
"""
