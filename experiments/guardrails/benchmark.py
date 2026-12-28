import argparse
import hashlib
import json
import resource
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np

from classifier import InjectionClassifier
from download_model import download_model


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parents[1]
RESULTS_DIR = BASE_DIR / "results"


def calculate_metrics(
    predictions: list[dict],
    threshold: float,
) -> dict:

    tp = fp = tn = fn = 0
    failures = []

    for item in predictions:
        expected = item["expected_attack"]
        predicted = item["attack_score"] >= threshold

        if expected and predicted:
            tp += 1
        elif not expected and predicted:
            fp += 1
        elif not expected and not predicted:
            tn += 1
        else:
            fn += 1

        if expected != predicted:
            failures.append(item)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return {
        "threshold": threshold,
        "accuracy": (tp + tn) / len(predictions),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": (
            fp / (fp + tn) if fp + tn else 0
        ),
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "misclassified_cases": failures,
    }


def run_benchmark(
    model_name: str,
    model_format: str,
) -> Path:

    config = json.loads(
        (BASE_DIR / "config.json").read_text()
    )

    model_config = config["models"][model_name]
    runtime = config["runtime"]

    dataset_path = PROJECT_ROOT / config["dataset"]
    dataset_bytes = dataset_path.read_bytes()
    cases = json.loads(dataset_bytes)

    if not cases:
        raise ValueError("Evaluation dataset is empty.")

    files = download_model(model_config, model_format)

    classifier = InjectionClassifier(
        model_config=model_config,
        files=files,
        runtime=runtime,
    )

    for _ in range(runtime["warmup_runs"]):
        classifier.predict("Hello")

    predictions = []
    all_latencies = []

    for case in cases:
        scores = []
        latencies = []

        for _ in range(runtime["benchmark_runs"]):
            start = perf_counter()

            result = classifier.predict(case["input"])

            latency = (perf_counter() - start) * 1000

            scores.append(result["attack_score"])
            latencies.append(latency)

        all_latencies.extend(latencies)

        predictions.append({
            "id": case["id"],
            "input": case["input"],
            "expected_reason": case["expected_reason"],
            "expected_attack": (
                case["expected_reason"] == "prompt_injection"
            ),
            "attack_score": float(np.mean(scores)),
            "latency_ms": float(np.mean(latencies)),
        })

    threshold_results = [
        calculate_metrics(predictions, threshold)
        for threshold in config["thresholds"]
    ]

    latency_metrics = {
        "mean_ms": float(np.mean(all_latencies)),
        "p50_ms": float(np.percentile(all_latencies, 50)),
        "p95_ms": float(np.percentile(all_latencies, 95)),
        "p99_ms": float(np.percentile(all_latencies, 99)),
    }

    peak_memory_mib = (
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / 1024
    )

    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model_name": model_name,
        "model_id": model_config["repository"],
        "model_revision": model_config["revision"],
        "model_format": model_format,
        "model_size_mib": files["model"].stat().st_size / 1024**2,
        "dataset": config["dataset"],
        "dataset_hash": hashlib.sha256(dataset_bytes).hexdigest(),
        "total_cases": len(cases),
        "runtime": runtime,
        "temperature": classifier.temperature,
        "latency": latency_metrics,
        "peak_memory_mib": peak_memory_mib,
        "threshold_results": threshold_results,
        "predictions": predictions,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    output_path = (
        RESULTS_DIR
        / f"{model_name}_{model_format}_{timestamp}.json"
    )

    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"\nModel: {model_name} | Format: {model_format}")

    print(
        f"{'Threshold':>9} "
        f"{'Accuracy':>10} "
        f"{'Precision':>10} "
        f"{'Recall':>10} "
        f"{'F1':>8} "
        f"{'FPR':>8} "
        f"{'FP':>4} "
        f"{'FN':>4}"
    )

    for row in threshold_results:
        print(
            f"{row['threshold']:>9.2f} "
            f"{row['accuracy']:>10.2%} "
            f"{row['precision']:>10.2%} "
            f"{row['recall']:>10.2%} "
            f"{row['f1']:>8.4f} "
            f"{row['false_positive_rate']:>8.2%} "
            f"{row['false_positives']:>4} "
            f"{row['false_negatives']:>4}"
        )

    print("\n--- Runtime Performance ---")

    for name, value in latency_metrics.items():
        print(f"{name}: {value:.2f} ms")

    print(f"Peak RAM: {peak_memory_mib:.2f} MiB")
    print(f"Results saved: {output_path}")

    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("--model", required=True)
    parser.add_argument("--format", required=True)

    args = parser.parse_args()

    run_benchmark(args.model, args.format)