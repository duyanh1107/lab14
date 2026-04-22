import asyncio
import json
import os
import statistics
import time
from pathlib import Path
from typing import Dict, List, Tuple

from agent.main_agent import MainAgent
from data.synthetic_gen import main as generate_dataset
from engine.llm_judge import LLMJudge
from engine.retrieval_eval import RetrievalEvaluator
from engine.runner import BenchmarkRunner


DATASET_PATH = Path("data/golden_set.jsonl")


def load_dataset() -> List[Dict]:
    if not DATASET_PATH.exists():
        generate_dataset()

    with DATASET_PATH.open("r", encoding="utf-8") as f:
        dataset = [json.loads(line) for line in f if line.strip()]

    if len(dataset) < 50:
        raise ValueError(f"Expected at least 50 benchmark cases, found {len(dataset)}")

    return dataset


def percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * pct)))
    return ordered[index]


def summarize(agent_version: str, results: List[Dict], runtime_seconds: float) -> Dict:
    total = len(results)
    latencies = [row["latency"] for row in results]
    costs = [row["cost"] for row in results]
    tokens = [row["tokens_used"] for row in results]
    scores = [row["judge"]["final_score"] for row in results]
    hit_rates = [row["ragas"]["retrieval"]["hit_rate"] for row in results]
    mrrs = [row["ragas"]["retrieval"]["mrr"] for row in results]
    faithfulness = [row["ragas"]["faithfulness"] for row in results]
    relevancy = [row["ragas"]["relevancy"] for row in results]
    agreements = [row["judge"]["agreement_rate"] for row in results]
    pass_count = sum(1 for row in results if row["status"] == "pass")

    return {
        "metadata": {
            "version": agent_version,
            "total": total,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "runtime_seconds": round(runtime_seconds, 3),
        },
        "metrics": {
            "avg_score": round(statistics.mean(scores), 3),
            "pass_rate": round(pass_count / total, 3),
            "hit_rate": round(statistics.mean(hit_rates), 3),
            "mrr": round(statistics.mean(mrrs), 3),
            "faithfulness": round(statistics.mean(faithfulness), 3),
            "relevancy": round(statistics.mean(relevancy), 3),
            "agreement_rate": round(statistics.mean(agreements), 3),
            "avg_latency_seconds": round(statistics.mean(latencies), 4),
            "p95_latency_seconds": round(percentile(latencies, 0.95), 4),
            "total_cost_usd": round(sum(costs), 6),
            "avg_cost_usd": round(statistics.mean(costs), 8),
            "total_tokens": sum(tokens),
        },
    }


async def run_benchmark(agent_version: str) -> Tuple[List[Dict], Dict]:
    dataset = load_dataset()
    runner = BenchmarkRunner(MainAgent(agent_version), RetrievalEvaluator(), LLMJudge())
    start = time.perf_counter()
    results = await runner.run_all(dataset)
    runtime = time.perf_counter() - start
    return results, summarize(agent_version, results, runtime)


def release_gate(v1_summary: Dict, v2_summary: Dict) -> Dict:
    v1 = v1_summary["metrics"]
    v2 = v2_summary["metrics"]
    deltas = {
        "avg_score": round(v2["avg_score"] - v1["avg_score"], 3),
        "hit_rate": round(v2["hit_rate"] - v1["hit_rate"], 3),
        "mrr": round(v2["mrr"] - v1["mrr"], 3),
        "cost": round(v2["avg_cost_usd"] - v1["avg_cost_usd"], 8),
        "latency": round(v2["avg_latency_seconds"] - v1["avg_latency_seconds"], 4),
    }
    approve = (
        v2["avg_score"] >= 3.0
        and v2["hit_rate"] >= 0.85
        and v2["agreement_rate"] >= 0.75
        and deltas["avg_score"] >= -0.1
        and deltas["cost"] <= 0.00001
        and v2["p95_latency_seconds"] < 2.0
    )
    return {
        "decision": "release" if approve else "rollback",
        "deltas": deltas,
        "thresholds": {
            "avg_score_min": 3.0,
            "hit_rate_min": 0.85,
            "agreement_rate_min": 0.75,
            "max_score_drop": 0.1,
            "p95_latency_max_seconds": 2.0,
        },
    }


async def main() -> None:
    v1_results, v1_summary = await run_benchmark("Agent_V1_Base")
    v2_results, v2_summary = await run_benchmark("Agent_V2_Optimized")
    gate = release_gate(v1_summary, v2_summary)
    v2_summary["regression"] = {
        "baseline": v1_summary,
        "gate": gate,
    }

    os.makedirs("reports", exist_ok=True)
    with open("reports/summary.json", "w", encoding="utf-8") as f:
        json.dump(v2_summary, f, ensure_ascii=False, indent=2)
    with open("reports/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "baseline_results": v1_results,
                "candidate_results": v2_results,
                "release_gate": gate,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print("Benchmark complete")
    print(f"Cases: {v2_summary['metadata']['total']}")
    print(f"Average score: {v2_summary['metrics']['avg_score']}")
    print(f"Hit Rate: {v2_summary['metrics']['hit_rate']}")
    print(f"MRR: {v2_summary['metrics']['mrr']}")
    print(f"Agreement Rate: {v2_summary['metrics']['agreement_rate']}")
    print(f"Release gate: {gate['decision']}")


if __name__ == "__main__":
    asyncio.run(main())
