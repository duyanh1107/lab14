from typing import Dict, List


class RetrievalEvaluator:
    def calculate_hit_rate(self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = 3) -> float:
        top_retrieved = set(retrieved_ids[:top_k])
        return 1.0 if any(doc_id in top_retrieved for doc_id in expected_ids) else 0.0

    def calculate_mrr(self, expected_ids: List[str], retrieved_ids: List[str]) -> float:
        expected = set(expected_ids)
        for index, doc_id in enumerate(retrieved_ids, start=1):
            if doc_id in expected:
                return 1.0 / index
        return 0.0

    def _lexical_overlap(self, expected_answer: str, answer: str) -> float:
        expected_terms = {term.lower().strip(".,:;!?") for term in expected_answer.split() if len(term) > 3}
        answer_terms = {term.lower().strip(".,:;!?") for term in answer.split() if len(term) > 3}
        if not expected_terms:
            return 0.0
        return len(expected_terms.intersection(answer_terms)) / len(expected_terms)

    async def score(self, test_case: Dict, response: Dict) -> Dict:
        expected_ids = test_case.get("expected_retrieval_ids", [])
        retrieved_ids = response.get("retrieved_ids", [])
        answer = response.get("answer", "")
        expected_answer = test_case.get("expected_answer", "")
        overlap = self._lexical_overlap(expected_answer, answer)

        return {
            "faithfulness": round(min(1.0, 0.35 + overlap), 3),
            "relevancy": round(min(1.0, 0.4 + overlap), 3),
            "retrieval": {
                "hit_rate": self.calculate_hit_rate(expected_ids, retrieved_ids),
                "mrr": self.calculate_mrr(expected_ids, retrieved_ids),
                "expected_ids": expected_ids,
                "retrieved_ids": retrieved_ids,
            },
        }

    async def evaluate_batch(self, dataset: List[Dict]) -> Dict:
        hit_rates = []
        mrrs = []
        for row in dataset:
            expected_ids = row.get("expected_retrieval_ids", [])
            retrieved_ids = row.get("retrieved_ids", [])
            hit_rates.append(self.calculate_hit_rate(expected_ids, retrieved_ids))
            mrrs.append(self.calculate_mrr(expected_ids, retrieved_ids))
        total = max(1, len(dataset))
        return {"avg_hit_rate": sum(hit_rates) / total, "avg_mrr": sum(mrrs) / total}
