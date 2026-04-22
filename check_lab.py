import json
import os


def validate_lab() -> bool:
    print("Checking submission format...")

    required_files = [
        "reports/summary.json",
        "reports/benchmark_results.json",
        "analysis/failure_analysis.md",
    ]

    missing = []
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"[OK] Found: {file_path}")
        else:
            print(f"[MISSING] {file_path}")
            missing.append(file_path)

    if missing:
        print(f"\nSubmission is missing {len(missing)} required file(s).")
        return False

    try:
        with open("reports/summary.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        print(f"[ERROR] reports/summary.json is not valid JSON: {exc}")
        return False

    if "metrics" not in data or "metadata" not in data:
        print("[ERROR] summary.json must contain 'metrics' and 'metadata'.")
        return False

    metrics = data["metrics"]

    print("\n--- Quick Stats ---")
    print(f"Total cases: {data['metadata'].get('total', 'N/A')}")
    print(f"Average score: {metrics.get('avg_score', 0):.2f}")

    if "hit_rate" in metrics:
        print(f"[OK] Retrieval metrics found. Hit Rate: {metrics['hit_rate'] * 100:.1f}%")
    else:
        print("[WARN] Missing retrieval metric: hit_rate")

    if "mrr" in metrics:
        print(f"[OK] Retrieval metrics found. MRR: {metrics['mrr']:.3f}")
    else:
        print("[WARN] Missing retrieval metric: mrr")

    if "agreement_rate" in metrics:
        print(f"[OK] Multi-judge metric found. Agreement Rate: {metrics['agreement_rate'] * 100:.1f}%")
    else:
        print("[WARN] Missing multi-judge metric: agreement_rate")

    if data["metadata"].get("version"):
        print("[OK] Agent version metadata found.")

    if data.get("regression", {}).get("gate", {}).get("decision"):
        print(f"[OK] Regression release gate: {data['regression']['gate']['decision']}")
    else:
        print("[WARN] Missing regression release gate decision.")

    print("\nSubmission is ready for grading.")
    return True


if __name__ == "__main__":
    validate_lab()
