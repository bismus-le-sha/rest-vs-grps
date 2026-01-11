"""
Скрипт запуска всех нагрузочных тестов.

Использование:
    python run_tests.py [scenario] [--service rest|grpc|both]
    
Примеры:
    python run_tests.py sanity --service both
    python run_tests.py normal --service rest
    python run_tests.py stress --service grpc
"""

import subprocess
import sys
import os
import time
import argparse
from pathlib import Path
from datetime import datetime

# Добавляем путь к сценариям
sys.path.insert(0, str(Path(__file__).parent))
from scenarios.config import SCENARIOS, get_locust_args, print_scenario_info


# Пути
PROJECT_ROOT = Path(__file__).parent.parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
REST_LOCUST = Path(__file__).parent / "rest_locustfile.py"
GRPC_LOCUST = Path(__file__).parent / "grpc_locustfile.py"

# Конфигурация сервисов
REST_HOST = os.getenv("REST_HOST", "http://localhost:8000")
GRPC_HOST = os.getenv("GRPC_HOST", "localhost")
GRPC_PORT = os.getenv("GRPC_PORT", "50051")


def ensure_results_dir():
    """Создание директории для результатов."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = RESULTS_DIR / timestamp
    run_dir.mkdir(exist_ok=True)
    return run_dir


def run_rest_test(scenario: str, results_dir: Path) -> bool:
    """Запуск теста REST сервиса."""
    print(f"\n{'='*60}")
    print(f"Running REST test: {scenario}")
    print(f"{'='*60}")
    
    args = get_locust_args(scenario, "rest")
    cmd = [
        sys.executable, "-m", "locust",
        "-f", str(REST_LOCUST),
        f"--host={REST_HOST}",
        *args
    ]
    
    # Переопределяем пути к результатам
    cmd = [
        sys.executable, "-m", "locust",
        "-f", str(REST_LOCUST),
        f"--host={REST_HOST}",
        "--users", str(SCENARIOS[scenario]["users"]),
        "--spawn-rate", str(SCENARIOS[scenario]["spawn_rate"]),
        "--run-time", SCENARIOS[scenario]["run_time"],
        "--headless",
        f"--csv={results_dir}/rest_{scenario}",
        f"--html={results_dir}/rest_{scenario}.html"
    ]
    
    print(f"Command: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode == 0


def run_grpc_test(scenario: str, results_dir: Path) -> bool:
    """Запуск теста gRPC сервиса."""
    print(f"\n{'='*60}")
    print(f"Running gRPC test: {scenario}")
    print(f"{'='*60}")
    
    env = os.environ.copy()
    env["GRPC_HOST"] = GRPC_HOST
    env["GRPC_PORT"] = GRPC_PORT
    
    cmd = [
        sys.executable, "-m", "locust",
        "-f", str(GRPC_LOCUST),
        "--users", str(SCENARIOS[scenario]["users"]),
        "--spawn-rate", str(SCENARIOS[scenario]["spawn_rate"]),
        "--run-time", SCENARIOS[scenario]["run_time"],
        "--headless",
        f"--csv={results_dir}/grpc_{scenario}",
        f"--html={results_dir}/grpc_{scenario}.html"
    ]
    
    print(f"Command: {' '.join(cmd)}")
    result = subprocess.run(cmd, env=env)
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(description="Run load tests for REST and gRPC services")
    parser.add_argument(
        "scenario",
        choices=list(SCENARIOS.keys()),
        help="Test scenario to run"
    )
    parser.add_argument(
        "--service",
        choices=["rest", "grpc", "both"],
        default="both",
        help="Which service to test"
    )
    parser.add_argument(
        "--info",
        action="store_true",
        help="Only print scenario info, don't run tests"
    )
    
    args = parser.parse_args()
    
    if args.info:
        print_scenario_info(args.scenario)
        return
    
    # Показываем информацию о сценарии
    print_scenario_info(args.scenario)
    
    # Создаём директорию для результатов
    results_dir = ensure_results_dir()
    print(f"\nResults will be saved to: {results_dir}")
    
    # Запуск тестов
    success = True
    
    if args.service in ["rest", "both"]:
        if not run_rest_test(args.scenario, results_dir):
            print("REST test failed!")
            success = False
    
    if args.service in ["grpc", "both"]:
        # Пауза между тестами для стабилизации
        if args.service == "both":
            print("\nWaiting 10 seconds before gRPC test...")
            time.sleep(10)
        
        if not run_grpc_test(args.scenario, results_dir):
            print("gRPC test failed!")
            success = False
    
    # Итоги
    print(f"\n{'='*60}")
    print("Test Results Summary")
    print(f"{'='*60}")
    print(f"Results directory: {results_dir}")
    print(f"Status: {'SUCCESS' if success else 'FAILED'}")
    
    # Список файлов результатов
    print("\nGenerated files:")
    for f in results_dir.glob("*"):
        print(f"  - {f.name}")
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
