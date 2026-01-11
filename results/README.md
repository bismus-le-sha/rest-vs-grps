# Results Directory

This directory contains load test results.

Each test run creates a subdirectory with timestamp, containing:

- `rest_<scenario>_stats.csv` - REST service statistics
- `grpc_<scenario>_stats.csv` - gRPC service statistics
- `*_stats_history.csv` - Time-series data
- `*.html` - Visual reports

## Analyzing Results

```bash
python tests/locust/analyze_results.py results/<timestamp>
```

## File Structure

```
results/
├── 20260111_120000/
│   ├── rest_sanity_stats.csv
│   ├── rest_sanity_stats_history.csv
│   ├── rest_sanity.html
│   ├── grpc_sanity_stats.csv
│   ├── grpc_sanity_stats_history.csv
│   └── grpc_sanity.html
└── ...
```
