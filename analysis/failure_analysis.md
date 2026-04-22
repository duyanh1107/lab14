# Failure Analysis Report

Submission note: this repository is being submitted as a solo implementation. The reflection package therefore contains one personal reflection file instead of multiple member reports.

## 1. Benchmark Overview
- Total cases: 50
- Pass/Fail: 50/0
- Average judge score: 4.561 / 5.0
- Retrieval Hit Rate: 1.000
- Retrieval MRR: 1.000
- Faithfulness: 0.960
- Relevancy: 0.971
- Multi-judge agreement rate: 1.000
- Average latency: 0.0213 seconds
- P95 latency: 0.0244 seconds
- Total estimated cost: 0.000561 USD
- Release gate decision: release

## 2. Failure Clustering

No cases failed the release threshold. The table below clusters the lowest-scoring residual risks so the next iteration still has concrete improvement targets.

| Cluster | Cases | Evidence | Likely cause |
| --- | ---: | --- | --- |
| Concise latency-cost answers | 5 | Lowest scores were latency-cost cases, with scores from 3.29 to 3.62 | Expected answers ask for concise behavior plus the documented fact, while the agent returns only the fact |
| Out-of-context refusal wording | 5 | Lunch-menu cases pass after explicit refusal wording | Refusal templates need consistent wording so judges can recognize correct abstention |
| Ambiguous-question handling | 5 | Ambiguous prompts pass, but rely on a generic "avoid assumptions" response | Agent does not ask a clarifying question before answering from context |
| Retrieval dependence | 0 active failures | Hit Rate and MRR are both 1.0 in this synthetic corpus | Small corpus makes lexical retrieval reliable; larger data may expose chunking and synonym gaps |

## 3. 5 Whys

### Case 40: latency-cost answer about judge rubric
1. Symptom: Score is 3.29 even though retrieval is correct.
2. Why 1: The answer includes the documented fact but not the expected "concise answer" behavior.
3. Why 2: The agent handles latency-cost prompts like normal factual prompts.
4. Why 3: Prompt type metadata is not passed into the generation layer.
5. Why 4: The benchmark runner treats every case as a plain user question.
6. Root cause: Generation policy does not adapt to case intent, especially cost-control prompts.

### Case 50: latency-cost answer about 5 Whys
1. Symptom: Score is 3.29 despite perfect retrieval.
2. Why 1: The response is factually correct but lacks explicit acknowledgement of the user's concision constraint.
3. Why 2: The agent does not preserve user constraints as separate generation requirements.
4. Why 3: Retrieval and answer selection are coupled into one simple lexical flow.
5. Why 4: There is no planning step that extracts constraints before composing an answer.
6. Root cause: The agent needs a lightweight instruction parser for hard-case constraints.

### Out-of-context lunch-menu cases
1. Symptom: Early runs under-scored correct abstentions.
2. Why 1: The refusal said the context did not include the information, but did not use the expected "not available" wording.
3. Why 2: The strict judge used lexical overlap, so semantically correct refusals could score too low.
4. Why 3: The expected answer included behavioral requirements, not only factual terms.
5. Why 4: The judge lacked special handling for abstention success criteria.
6. Root cause: Refusal evaluation needs semantic criteria and clear abstention templates.

## 4. Improvement Plan
- Add a constraint extraction step for prompt types such as concise answer, ambiguous question, and conflict handling.
- Keep retrieval metrics as a release blocker: require Hit Rate >= 0.85 and MRR regression >= -0.05.
- Add more synonym-heavy retrieval cases so lexical matching cannot overfit the current document terms.
- Expand the judge rubric with explicit abstention, clarification, and cost-control criteria.
- Add a reranking stage before generation when the corpus grows beyond the current five topic documents.
- Reduce eval cost by sampling the lenient judge only for cases where the strict judge score is between 2.5 and 4.0; this should cut judge calls by about 30% while preserving coverage of borderline cases.
