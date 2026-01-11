"""
Скрипт для визуализации результатов нагрузочного тестирования REST vs gRPC.
Генерирует графики для включения в отчёт.

Использование:
    python scripts/visualize_results.py

Результаты сохраняются в директорию docs/images/
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

# Настройка стиля графиков
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 11
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['axes.labelsize'] = 12

# Пути
RESULTS_DIR = Path(__file__).parent.parent / "results"
OUTPUT_DIR = Path(__file__).parent.parent / "docs" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Цвета для REST и gRPC
COLORS = {
    'REST': '#E74C3C',  # Красный
    'gRPC': '#3498DB',  # Синий
}


def load_stats(scenario: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Загрузка статистики для REST и gRPC."""
    rest_path = RESULTS_DIR / f"rest_{scenario}_stats.csv"
    grpc_path = RESULTS_DIR / f"grpc_{scenario}_stats.csv"
    
    rest_df = pd.read_csv(rest_path)
    grpc_df = pd.read_csv(grpc_path)
    
    return rest_df, grpc_df


def plot_latency_comparison():
    """График 1: Сравнение средней латентности по сценариям."""
    scenarios = ['sanity', 'normal', 'stress']
    scenario_labels = ['Sanity\n(10 users)', 'Normal\n(100 users)', 'Stress\n(500 users)']
    
    rest_latencies = []
    grpc_latencies = []
    
    for scenario in scenarios:
        rest_df, grpc_df = load_stats(scenario)
        # Берём агрегированную строку (последняя)
        rest_avg = rest_df[rest_df['Name'] == 'Aggregated']['Average Response Time'].values
        grpc_avg = grpc_df[grpc_df['Name'] == 'Aggregated']['Average Response Time'].values
        
        if len(rest_avg) == 0:
            rest_avg = rest_df.iloc[-1]['Average Response Time']
        else:
            rest_avg = rest_avg[0]
            
        if len(grpc_avg) == 0:
            grpc_avg = grpc_df.iloc[-1]['Average Response Time']
        else:
            grpc_avg = grpc_avg[0]
        
        rest_latencies.append(rest_avg)
        grpc_latencies.append(grpc_avg)
    
    x = np.arange(len(scenarios))
    width = 0.35
    
    fig, ax = plt.subplots()
    bars1 = ax.bar(x - width/2, rest_latencies, width, label='REST', color=COLORS['REST'])
    bars2 = ax.bar(x + width/2, grpc_latencies, width, label='gRPC', color=COLORS['gRPC'])
    
    ax.set_ylabel('Средняя латентность (мс)')
    ax.set_title('Сравнение средней латентности REST и gRPC')
    ax.set_xticks(x)
    ax.set_xticklabels(scenario_labels)
    ax.legend()
    
    # Добавляем значения над столбцами
    for bar, val in zip(bars1, rest_latencies):
        ax.annotate(f'{val:.1f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=10)
    for bar, val in zip(bars2, grpc_latencies):
        ax.annotate(f'{val:.1f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'latency_comparison.png', dpi=150)
    plt.close()
    print("Сохранено: latency_comparison.png")


def plot_percentiles_comparison():
    """График 2: Сравнение перцентилей (p50, p95, p99) при Stress тесте."""
    rest_df, grpc_df = load_stats('stress')
    
    # Агрегированные данные
    rest_agg = rest_df[rest_df['Name'] == 'Aggregated'].iloc[0] if len(rest_df[rest_df['Name'] == 'Aggregated']) > 0 else rest_df.iloc[-1]
    grpc_agg = grpc_df[grpc_df['Name'] == 'Aggregated'].iloc[0] if len(grpc_df[grpc_df['Name'] == 'Aggregated']) > 0 else grpc_df.iloc[-1]
    
    percentiles = ['p50', 'p95', 'p99']
    percentile_cols = ['50%', '95%', '99%']
    
    rest_values = [rest_agg[col] for col in percentile_cols]
    grpc_values = [grpc_agg[col] for col in percentile_cols]
    
    x = np.arange(len(percentiles))
    width = 0.35
    
    fig, ax = plt.subplots()
    bars1 = ax.bar(x - width/2, rest_values, width, label='REST', color=COLORS['REST'])
    bars2 = ax.bar(x + width/2, grpc_values, width, label='gRPC', color=COLORS['gRPC'])
    
    ax.set_ylabel('Латентность (мс)')
    ax.set_title('Сравнение перцентилей латентности (Stress Test, 500 users)')
    ax.set_xticks(x)
    ax.set_xticklabels(percentiles)
    ax.legend()
    
    for bar, val in zip(bars1, rest_values):
        ax.annotate(f'{val:.0f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=10)
    for bar, val in zip(bars2, grpc_values):
        ax.annotate(f'{val:.0f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'percentiles_stress.png', dpi=150)
    plt.close()
    print("Сохранено: percentiles_stress.png")


def plot_operations_comparison():
    """График 3: Сравнение латентности по операциям (Normal Load)."""
    rest_df, grpc_df = load_stats('normal')
    
    # Маппинг операций
    operations_map = {
        'GetTerm': ('/terms/[id]', 'GetTerm'),
        'SearchTerms': ('/terms/search', 'SearchTerms'),
        'AddTerm': ('/terms [POST]', 'AddTerm'),
        'ListTerms': ('/terms [LIST]', 'ListTerms'),
        'Health': ('/health', 'Health'),
    }
    
    operations = []
    rest_values = []
    grpc_values = []
    
    for op_name, (rest_name, grpc_name) in operations_map.items():
        rest_row = rest_df[rest_df['Name'].str.contains(rest_name.replace('[', '\\[').replace(']', '\\]'), regex=True, na=False)]
        grpc_row = grpc_df[grpc_df['Name'] == grpc_name]
        
        if len(rest_row) > 0 and len(grpc_row) > 0:
            operations.append(op_name)
            rest_values.append(rest_row.iloc[0]['Average Response Time'])
            grpc_values.append(grpc_row.iloc[0]['Average Response Time'])
    
    x = np.arange(len(operations))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars1 = ax.bar(x - width/2, rest_values, width, label='REST', color=COLORS['REST'])
    bars2 = ax.bar(x + width/2, grpc_values, width, label='gRPC', color=COLORS['gRPC'])
    
    ax.set_ylabel('Средняя латентность (мс)')
    ax.set_title('Сравнение латентности по операциям (Normal Load, 100 users)')
    ax.set_xticks(x)
    ax.set_xticklabels(operations)
    ax.legend()
    
    for bar, val in zip(bars1, rest_values):
        ax.annotate(f'{val:.2f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=9)
    for bar, val in zip(bars2, grpc_values):
        ax.annotate(f'{val:.2f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'operations_comparison.png', dpi=150)
    plt.close()
    print("Сохранено: operations_comparison.png")


def plot_degradation():
    """График 4: Деградация производительности при увеличении нагрузки."""
    scenarios = ['sanity', 'normal', 'stress']
    users = [10, 100, 500]
    
    rest_avg = []
    grpc_avg = []
    rest_p99 = []
    grpc_p99 = []
    
    for scenario in scenarios:
        rest_df, grpc_df = load_stats(scenario)
        
        rest_agg = rest_df[rest_df['Name'] == 'Aggregated']
        grpc_agg = grpc_df[grpc_df['Name'] == 'Aggregated']
        
        if len(rest_agg) == 0:
            rest_agg = rest_df.iloc[[-1]]
        if len(grpc_agg) == 0:
            grpc_agg = grpc_df.iloc[[-1]]
        
        rest_avg.append(rest_agg.iloc[0]['Average Response Time'])
        grpc_avg.append(grpc_agg.iloc[0]['Average Response Time'])
        rest_p99.append(rest_agg.iloc[0]['99%'])
        grpc_p99.append(grpc_agg.iloc[0]['99%'])
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    # График средней латентности
    ax1.plot(users, rest_avg, 'o-', color=COLORS['REST'], label='REST', linewidth=2, markersize=8)
    ax1.plot(users, grpc_avg, 's-', color=COLORS['gRPC'], label='gRPC', linewidth=2, markersize=8)
    ax1.set_xlabel('Количество пользователей')
    ax1.set_ylabel('Средняя латентность (мс)')
    ax1.set_title('Деградация средней латентности')
    ax1.legend()
    ax1.set_xscale('log')
    ax1.set_xticks(users)
    ax1.set_xticklabels(users)
    ax1.grid(True, alpha=0.3)
    
    # График p99
    ax2.plot(users, rest_p99, 'o-', color=COLORS['REST'], label='REST', linewidth=2, markersize=8)
    ax2.plot(users, grpc_p99, 's-', color=COLORS['gRPC'], label='gRPC', linewidth=2, markersize=8)
    ax2.set_xlabel('Количество пользователей')
    ax2.set_ylabel('p99 латентность (мс)')
    ax2.set_title('Деградация p99 латентности')
    ax2.legend()
    ax2.set_xscale('log')
    ax2.set_xticks(users)
    ax2.set_xticklabels(users)
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'degradation.png', dpi=150)
    plt.close()
    print("Сохранено: degradation.png")


def plot_improvement_percentage():
    """График 5: Процент улучшения gRPC относительно REST."""
    scenarios = ['Sanity\n(10 users)', 'Normal\n(100 users)', 'Stress\n(500 users)']
    
    # Данные из отчёта
    avg_improvement = [55, 63, 89]
    p99_improvement = [88, 82, 93]
    
    x = np.arange(len(scenarios))
    width = 0.35
    
    fig, ax = plt.subplots()
    bars1 = ax.bar(x - width/2, avg_improvement, width, label='Avg латентность', color='#2ECC71')
    bars2 = ax.bar(x + width/2, p99_improvement, width, label='p99 латентность', color='#9B59B6')
    
    ax.set_ylabel('Улучшение gRPC относительно REST (%)')
    ax.set_title('Преимущество gRPC по латентности')
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios)
    ax.legend()
    ax.set_ylim(0, 100)
    
    # Добавляем горизонтальную линию ожидаемого улучшения
    ax.axhline(y=40, color='gray', linestyle='--', alpha=0.5, label='Ожидаемое (40%)')
    ax.axhline(y=20, color='gray', linestyle=':', alpha=0.5, label='Ожидаемое (20%)')
    
    for bar, val in zip(bars1, avg_improvement):
        ax.annotate(f'{val}%', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=10, fontweight='bold')
    for bar, val in zip(bars2, p99_improvement):
        ax.annotate(f'{val}%', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'improvement_percentage.png', dpi=150)
    plt.close()
    print("Сохранено: improvement_percentage.png")


def plot_requests_distribution():
    """График 6: Распределение запросов по операциям (Stress Test)."""
    rest_df, grpc_df = load_stats('stress')
    
    # Исключаем агрегированную строку
    rest_ops = rest_df[rest_df['Name'] != 'Aggregated'].copy()
    grpc_ops = grpc_df[grpc_df['Name'] != 'Aggregated'].copy()
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # REST
    rest_ops = rest_ops[rest_ops['Request Count'] > 0]
    ax1.pie(rest_ops['Request Count'], labels=rest_ops['Name'], autopct='%1.1f%%',
            colors=plt.cm.Reds(np.linspace(0.3, 0.8, len(rest_ops))))
    ax1.set_title('REST: Распределение запросов')
    
    # gRPC
    grpc_ops = grpc_ops[grpc_ops['Request Count'] > 0]
    ax2.pie(grpc_ops['Request Count'], labels=grpc_ops['Name'], autopct='%1.1f%%',
            colors=plt.cm.Blues(np.linspace(0.3, 0.8, len(grpc_ops))))
    ax2.set_title('gRPC: Распределение запросов')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'requests_distribution.png', dpi=150)
    plt.close()
    print("Сохранено: requests_distribution.png")


def main():
    """Генерация всех графиков."""
    print("Генерация графиков для отчёта...")
    print(f"Директория результатов: {RESULTS_DIR}")
    print(f"Директория вывода: {OUTPUT_DIR}")
    print()
    
    try:
        plot_latency_comparison()
        plot_percentiles_comparison()
        plot_operations_comparison()
        plot_degradation()
        plot_improvement_percentage()
        plot_requests_distribution()
        
        print()
        print("Все графики успешно сгенерированы!")
        print(f"Файлы находятся в: {OUTPUT_DIR}")
    except Exception as e:
        print(f"Ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
