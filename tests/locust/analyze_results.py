"""
Скрипт для анализа и сравнения результатов нагрузочного тестирования.
Парсит CSV файлы из Locust и генерирует сравнительные таблицы.

Использование:
    python analyze_results.py <results_dir>
    python analyze_results.py results/20260111_120000
"""

import sys
import os
import csv
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class TestResult:
    """Результаты теста для одного endpoint/метода."""
    name: str
    request_count: int
    failure_count: int
    avg_response_time: float
    min_response_time: float
    max_response_time: float
    median_response_time: float
    p95_response_time: float
    p99_response_time: float
    rps: float
    
    @property
    def error_rate(self) -> float:
        if self.request_count == 0:
            return 0
        return (self.failure_count / self.request_count) * 100


def parse_locust_stats_csv(filepath: Path) -> List[TestResult]:
    """Парсинг CSV файла статистики Locust."""
    results = []
    
    if not filepath.exists():
        print(f"Warning: {filepath} not found")
        return results
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Пропускаем агрегированную строку
            if row.get('Name') == 'Aggregated':
                continue
            
            try:
                result = TestResult(
                    name=row.get('Name', ''),
                    request_count=int(row.get('Request Count', 0)),
                    failure_count=int(row.get('Failure Count', 0)),
                    avg_response_time=float(row.get('Average Response Time', 0)),
                    min_response_time=float(row.get('Min Response Time', 0)),
                    max_response_time=float(row.get('Max Response Time', 0)),
                    median_response_time=float(row.get('50%', 0)),
                    p95_response_time=float(row.get('95%', 0)),
                    p99_response_time=float(row.get('99%', 0)),
                    rps=float(row.get('Requests/s', 0))
                )
                results.append(result)
            except (ValueError, KeyError) as e:
                print(f"Warning: Could not parse row: {e}")
    
    return results


def get_aggregated_stats(filepath: Path) -> Optional[TestResult]:
    """Получение агрегированной статистики."""
    if not filepath.exists():
        return None
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('Name') == 'Aggregated':
                try:
                    return TestResult(
                        name='Aggregated',
                        request_count=int(row.get('Request Count', 0)),
                        failure_count=int(row.get('Failure Count', 0)),
                        avg_response_time=float(row.get('Average Response Time', 0)),
                        min_response_time=float(row.get('Min Response Time', 0)),
                        max_response_time=float(row.get('Max Response Time', 0)),
                        median_response_time=float(row.get('50%', 0)),
                        p95_response_time=float(row.get('95%', 0)),
                        p99_response_time=float(row.get('99%', 0)),
                        rps=float(row.get('Requests/s', 0))
                    )
                except (ValueError, KeyError):
                    pass
    return None


def calculate_difference(rest_val: float, grpc_val: float) -> str:
    """Расчёт процентной разницы."""
    if rest_val == 0:
        return "N/A"
    diff = ((rest_val - grpc_val) / rest_val) * 100
    if diff > 0:
        return f"-{diff:.1f}% (gRPC faster)"
    else:
        return f"+{abs(diff):.1f}% (REST faster)"


def print_comparison_table(scenario: str, rest_stats: Optional[TestResult], 
                          grpc_stats: Optional[TestResult]):
    """Вывод сравнительной таблицы."""
    print(f"\n{'='*70}")
    print(f"Scenario: {scenario.upper()}")
    print(f"{'='*70}")
    
    if not rest_stats or not grpc_stats:
        print("Incomplete data for comparison")
        return
    
    headers = ["Metric", "REST", "gRPC", "Difference"]
    rows = [
        ("Avg Response Time (ms)", f"{rest_stats.avg_response_time:.2f}", 
         f"{grpc_stats.avg_response_time:.2f}",
         calculate_difference(rest_stats.avg_response_time, grpc_stats.avg_response_time)),
        
        ("Median (p50) (ms)", f"{rest_stats.median_response_time:.2f}", 
         f"{grpc_stats.median_response_time:.2f}",
         calculate_difference(rest_stats.median_response_time, grpc_stats.median_response_time)),
        
        ("p95 (ms)", f"{rest_stats.p95_response_time:.2f}", 
         f"{grpc_stats.p95_response_time:.2f}",
         calculate_difference(rest_stats.p95_response_time, grpc_stats.p95_response_time)),
        
        ("p99 (ms)", f"{rest_stats.p99_response_time:.2f}", 
         f"{grpc_stats.p99_response_time:.2f}",
         calculate_difference(rest_stats.p99_response_time, grpc_stats.p99_response_time)),
        
        ("RPS", f"{rest_stats.rps:.2f}", f"{grpc_stats.rps:.2f}",
         calculate_difference(grpc_stats.rps, rest_stats.rps)),  # Inverted: higher is better
        
        ("Total Requests", f"{rest_stats.request_count}", f"{grpc_stats.request_count}", "-"),
        
        ("Error Rate (%)", f"{rest_stats.error_rate:.2f}", f"{grpc_stats.error_rate:.2f}", "-"),
    ]
    
    # Print table
    col_widths = [25, 15, 15, 25]
    header_line = " | ".join(h.ljust(w) for h, w in zip(headers, col_widths))
    print(header_line)
    print("-" * len(header_line))
    
    for row in rows:
        print(" | ".join(str(c).ljust(w) for c, w in zip(row, col_widths)))


def print_operation_comparison(scenario: str, rest_results: List[TestResult], 
                               grpc_results: List[TestResult]):
    """Сравнение по операциям."""
    print(f"\nBy Operation ({scenario}):")
    print("-" * 60)
    
    # Map gRPC method names to REST endpoints
    mapping = {
        "/terms/[id]": "GetTerm",
        "/terms/search": "SearchTerms",
        "/terms [POST]": "AddTerm",
        "/terms [LIST]": "ListTerms",
    }
    
    rest_by_name = {r.name: r for r in rest_results}
    grpc_by_name = {r.name: r for r in grpc_results}
    
    for rest_name, grpc_name in mapping.items():
        rest_op = rest_by_name.get(rest_name)
        grpc_op = grpc_by_name.get(grpc_name)
        
        if rest_op and grpc_op:
            diff = calculate_difference(rest_op.avg_response_time, grpc_op.avg_response_time)
            print(f"  {rest_name:20} REST: {rest_op.avg_response_time:7.2f}ms | "
                  f"gRPC: {grpc_op.avg_response_time:7.2f}ms | {diff}")


def analyze_results_dir(results_dir: Path):
    """Анализ всех результатов в директории."""
    scenarios = ["sanity", "normal", "stress", "soak"]
    
    print("\n" + "=" * 70)
    print("REST vs gRPC Performance Analysis")
    print("=" * 70)
    print(f"Results directory: {results_dir}")
    
    for scenario in scenarios:
        rest_stats_file = results_dir / f"rest_{scenario}_stats.csv"
        grpc_stats_file = results_dir / f"grpc_{scenario}_stats.csv"
        
        if not rest_stats_file.exists() and not grpc_stats_file.exists():
            continue
        
        rest_agg = get_aggregated_stats(rest_stats_file)
        grpc_agg = get_aggregated_stats(grpc_stats_file)
        
        print_comparison_table(scenario, rest_agg, grpc_agg)
        
        rest_results = parse_locust_stats_csv(rest_stats_file)
        grpc_results = parse_locust_stats_csv(grpc_stats_file)
        
        if rest_results and grpc_results:
            print_operation_comparison(scenario, rest_results, grpc_results)
    
    print("\n" + "=" * 70)
    print("Analysis complete!")
    print("=" * 70)


def generate_markdown_table(results_dir: Path) -> str:
    """Генерация Markdown таблицы для отчёта."""
    scenarios = ["sanity", "normal", "stress", "soak"]
    output = []
    
    for scenario in scenarios:
        rest_stats_file = results_dir / f"rest_{scenario}_stats.csv"
        grpc_stats_file = results_dir / f"grpc_{scenario}_stats.csv"
        
        rest_agg = get_aggregated_stats(rest_stats_file)
        grpc_agg = get_aggregated_stats(grpc_stats_file)
        
        if not rest_agg or not grpc_agg:
            continue
        
        output.append(f"\n### {scenario.title()} Test\n")
        output.append("| Metric | REST | gRPC | Difference |")
        output.append("|--------|------|------|------------|")
        output.append(f"| Avg Response Time (ms) | {rest_agg.avg_response_time:.2f} | "
                     f"{grpc_agg.avg_response_time:.2f} | "
                     f"{calculate_difference(rest_agg.avg_response_time, grpc_agg.avg_response_time)} |")
        output.append(f"| p50 (ms) | {rest_agg.median_response_time:.2f} | "
                     f"{grpc_agg.median_response_time:.2f} | "
                     f"{calculate_difference(rest_agg.median_response_time, grpc_agg.median_response_time)} |")
        output.append(f"| p95 (ms) | {rest_agg.p95_response_time:.2f} | "
                     f"{grpc_agg.p95_response_time:.2f} | "
                     f"{calculate_difference(rest_agg.p95_response_time, grpc_agg.p95_response_time)} |")
        output.append(f"| p99 (ms) | {rest_agg.p99_response_time:.2f} | "
                     f"{grpc_agg.p99_response_time:.2f} | "
                     f"{calculate_difference(rest_agg.p99_response_time, grpc_agg.p99_response_time)} |")
        output.append(f"| RPS | {rest_agg.rps:.2f} | {grpc_agg.rps:.2f} | - |")
        output.append(f"| Error Rate (%) | {rest_agg.error_rate:.2f} | {grpc_agg.error_rate:.2f} | - |")
    
    return "\n".join(output)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze_results.py <results_directory>")
        print("\nExample: python analyze_results.py results/20260111_120000")
        sys.exit(1)
    
    results_path = Path(sys.argv[1])
    
    if not results_path.exists():
        print(f"Error: Directory {results_path} not found")
        sys.exit(1)
    
    analyze_results_dir(results_path)
    
    # Опционально: вывод Markdown
    if "--markdown" in sys.argv:
        print("\n\n--- MARKDOWN OUTPUT ---\n")
        print(generate_markdown_table(results_path))
