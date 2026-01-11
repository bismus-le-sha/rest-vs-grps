# REST vs gRPC: Сравнительный анализ производительности

Учебный проект для сравнения производительности REST (HTTP/1.1 + JSON) и gRPC (HTTP/2 + Protocol Buffers) на примере сервиса глоссария терминов.

## Структура проекта

```
rest-vs-grpc/
├── services/
│   ├── rest/              # FastAPI REST сервис
│   │   ├── main.py
│   │   └── models.py
│   ├── grpc/              # gRPC сервис
│   │   ├── server.py
│   │   ├── glossary.proto
│   │   └── glossary_pb2*.py  # Генерируется автоматически
│   └── shared/            # Общие компоненты
│       └── data_store.py
├── tests/
│   └── locust/            # Нагрузочные тесты
│       ├── rest_locustfile.py
│       └── grpc_locustfile.py
├── scripts/
│   └── visualize_results.py  # Генерация графиков
├── results/               # Результаты тестирования (CSV)
├── docs/
│   ├── REPORT.md          # Отчёт с результатами
│   └── images/            # Графики для отчёта
└── requirements.txt
```

## Быстрый старт

### 1. Установка зависимостей

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Генерация gRPC кода

```bash
python -m grpc_tools.protoc -I./services/grpc --python_out=./services/grpc --grpc_python_out=./services/grpc ./services/grpc/glossary.proto
```

### 3. Запуск сервисов

**Терминал 1 — REST сервис (порт 8000):**

```bash
uvicorn services.rest.main:app --port 8000
```

**Терминал 2 — gRPC сервис (порт 50051):**

```bash
python services/grpc/server.py --port 50051
```

### 4. Нагрузочное тестирование

**REST:**

```bash
locust -f tests/locust/rest_locustfile.py --host=http://localhost:8000 --users 100 --spawn-rate 10 --run-time 2m --headless --csv=results/rest_test
```

**gRPC:**

```bash
set GRPC_HOST=localhost
set GRPC_PORT=50051
locust -f tests/locust/grpc_locustfile.py --users 100 --spawn-rate 10 --run-time 2m --headless --csv=results/grpc_test
```

### 5. Генерация графиков

```bash
python scripts/visualize_results.py
```

Графики сохраняются в `docs/images/`.

## Сценарии тестирования

| Сценарий | Users | Spawn Rate | Duration | Цель                       |
| -------- | ----- | ---------- | -------- | -------------------------- |
| Sanity   | 10    | 1/s        | 30s      | Проверка работоспособности |
| Normal   | 100   | 10/s       | 2min     | Типичная рабочая нагрузка  |
| Stress   | 500   | 50/s       | 3min     | Поиск точки деградации     |

## Основные результаты

| Метрика              | REST    | gRPC    | Преимущество gRPC |
| -------------------- | ------- | ------- | ----------------- |
| Avg latency (Stress) | 7.41 мс | 0.82 мс | 89%               |
| p99 latency (Stress) | 46 мс   | 3 мс    | 93%               |
| Max latency (Stress) | 200 мс  | 14 мс   | 93%               |
| RPS                  | ~506    | ~508    | ~0%               |

Подробный анализ см. в [docs/REPORT.md](docs/REPORT.md).

## Технологический стек

| Компонент     | REST              | gRPC                      |
| ------------- | ----------------- | ------------------------- |
| Протокол      | HTTP/1.1          | HTTP/2                    |
| Формат данных | JSON              | Protocol Buffers          |
| Фреймворк     | FastAPI + Uvicorn | grpcio                    |
| Тестирование  | Locust            | Locust + grpc-interceptor |

## Допущения эксперимента

1. **In-memory хранилище** — исключено влияние I/O базы данных
2. **Localhost** — минимальная сетевая задержка
3. **Без TLS** — упрощение для чистоты сравнения протоколов
4. **Синхронная обработка** — одинаковые условия для обоих сервисов

## Лицензия

MIT
