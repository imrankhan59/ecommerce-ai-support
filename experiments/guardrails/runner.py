import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"


def main() -> None:

    config = json.loads(
        (BASE_DIR / "config.json").read_text()
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    comparisons = []
    failures = []

    for model_name, model_config in config["models"].items():

        if not model_config["enabled"]:
            continue

        for model_format in model_config["formats"]:

            print(
                f"\nBenchmarking {model_name} | {model_format}",
                flush=True,
            )

            pattern = f"{model_name}_{model_format}_*.json"
            existing = set(RESULTS_DIR.glob(pattern))

            process = subprocess.run([
                sys.executable,
                str(BASE_DIR / "benchmark.py"),
                "--model",
                model_name,
                "--format",
                model_format,
            ])

            if process.returncode != 0:
                failures.append({
                    "model": model_name,
                    "format": model_format,
                    "error": "Benchmark failed",
                })
                continue

            new_reports = set(RESULTS_DIR.glob(pattern)) - existing

            if len(new_reports) != 1:
                failures.append({
                    "model": model_name,
                    "format": model_format,
                    "error": "Expected exactly one new report",
                })
                continue

            report_path = new_reports.pop()
            report = json.loads(report_path.read_text())

            for row in report["threshold_results"]:
                comparisons.append({
                    "model": model_name,
                    "format": model_format,
                    "threshold": row["threshold"],
                    "accuracy": row["accuracy"],
                    "precision": row["precision"],
                    "recall": row["recall"],
                    "f1": row["f1"],
                    "false_positive_rate": row["false_positive_rate"],
                    "false_positives": row["false_positives"],
                    "false_negatives": row["false_negatives"],
                    "p95_ms": report["latency"]["p95_ms"],
                    "peak_memory_mib": report["peak_memory_mib"],
                    "model_size_mib": report["model_size_mib"],
                    "source_report": report_path.name,
                })

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    output_path = RESULTS_DIR / f"comparison_{timestamp}.json"

    output_path.write_text(
        json.dumps({
            "results": comparisons,
            "failures": failures,
        }, indent=2),
        encoding="utf-8",
    )

    print(f"\nComparison saved: {output_path}")
    print(f"Failed benchmarks: {len(failures)}")

    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()