"""
Конфигурации сценариев нагрузочного тестирования.

Каждый сценарий определяет:
- users: количество виртуальных пользователей
- spawn_rate: скорость создания пользователей (users/sec)
- run_time: длительность теста
- description: описание и цель
- hypothesis: гипотеза перед запуском
"""

SCENARIOS = {
    "sanity": {
        "users": 10,
        "spawn_rate": 1,
        "run_time": "30s",
        "description": "Sanity check — проверка работоспособности",
        "hypothesis": "Оба сервиса должны отвечать с латентностью <50ms, 0% ошибок",
        "expected_behavior": "Стабильная работа, минимальная нагрузка на ресурсы"
    },
    
    "normal": {
        "users": 100,
        "spawn_rate": 10,
        "run_time": "2m",
        "description": "Рабочая нагрузка — типичные условия эксплуатации",
        "hypothesis": "gRPC должен показать на 20-40% меньшую латентность благодаря бинарной сериализации и HTTP/2",
        "expected_behavior": "Линейный рост RPS с ростом пользователей, стабильная латентность"
    },
    
    "stress": {
        "users": 500,
        "spawn_rate": 50,
        "run_time": "3m",
        "description": "Stress test — поиск точки деградации",
        "hypothesis": "При 300-400 пользователях начнётся рост p99 латентности. gRPC деградирует позже из-за меньшего overhead",
        "expected_behavior": "Рост латентности, возможны таймауты, важно найти точку перегиба"
    },
    
    "soak": {
        "users": 100,
        "spawn_rate": 5,
        "run_time": "10m",
        "description": "Soak test — проверка стабильности под длительной нагрузкой",
        "hypothesis": "При стабильной нагрузке метрики должны оставаться постоянными. Memory leaks проявятся через 5+ минут",
        "expected_behavior": "Стабильные метрики, отсутствие деградации со временем"
    }
}


def get_locust_args(scenario: str, service: str = "rest") -> list:
    """
    Генерация аргументов командной строки для Locust.
    
    Args:
        scenario: Имя сценария из SCENARIOS
        service: 'rest' или 'grpc'
    
    Returns:
        Список аргументов для subprocess
    """
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {scenario}. Available: {list(SCENARIOS.keys())}")
    
    config = SCENARIOS[scenario]
    
    args = [
        "--users", str(config["users"]),
        "--spawn-rate", str(config["spawn_rate"]),
        "--run-time", config["run_time"],
        "--headless",
        f"--csv=results/{service}_{scenario}",
        f"--html=results/{service}_{scenario}.html"
    ]
    
    return args


def print_scenario_info(scenario: str):
    """Вывод информации о сценарии."""
    if scenario not in SCENARIOS:
        print(f"Unknown scenario: {scenario}")
        return
    
    config = SCENARIOS[scenario]
    print(f"""
{'=' * 60}
Сценарий: {scenario.upper()}
{'=' * 60}
{config['description']}

Параметры:
  Users:      {config['users']}
  Spawn rate: {config['spawn_rate']} users/sec
  Duration:   {config['run_time']}

Гипотеза:
  {config['hypothesis']}

Ожидаемое поведение:
  {config['expected_behavior']}
{'=' * 60}
""")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        print_scenario_info(sys.argv[1])
    else:
        print("Доступные сценарии:")
        for name in SCENARIOS:
            print(f"  - {name}")
        print("\nИспользование: python scenarios.py <scenario_name>")
