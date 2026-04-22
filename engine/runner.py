import asyncio
import time
from typing import Dict, List


class BenchmarkRunner:
    def __init__(self, agent, evaluator, judge):
        self.agent = agent
        self.evaluator = evaluator
        self.judge = judge

    async def run_single_test(self, test_case: Dict) -> Dict:
        start_time = time.perf_counter()
        response = await self.agent.query(test_case["question"])
        latency = time.perf_counter() - start_time

        ragas_scores = await self.evaluator.score(test_case, response)
        judge_result = await self.judge.evaluate_multi_judge(
            test_case["question"],
            response["answer"],
            test_case["expected_answer"],
        )

        return {
            "id": test_case.get("id"),
            "test_case": test_case["question"],
            "expected_answer": test_case["expected_answer"],
            "expected_retrieval_ids": test_case.get("expected_retrieval_ids", []),
            "agent_response": response["answer"],
            "retrieved_ids": response.get("retrieved_ids", []),
            "latency": round(latency, 4),
            "cost": response.get("metadata", {}).get("estimated_cost_usd", 0.0),
            "tokens_used": response.get("metadata", {}).get("tokens_used", 0),
            "ragas": ragas_scores,
            "judge": judge_result,
            "metadata": test_case.get("metadata", {}),
            "status": "fail" if judge_result["final_score"] < 3 else "pass",
        }

    async def run_all(self, dataset: List[Dict], batch_size: int = 10) -> List[Dict]:
        results = []
        for index in range(0, len(dataset), batch_size):
            batch = dataset[index : index + batch_size]
            batch_results = await asyncio.gather(*(self.run_single_test(case) for case in batch))
            results.extend(batch_results)
        return results
