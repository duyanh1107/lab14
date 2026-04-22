# Individual Reflection

**Student name:** Nguyen Duy Anh  
**Student ID:** 2A202600396

## Submission Mode
- This repository is submitted as a solo implementation rather than a multi-member team project.
- The single reflection file is intentional and represents the full engineering contribution for the submission.

## Contribution
- Implemented the offline golden dataset generator with 50 benchmark cases, including factual, adversarial, ambiguous, conflicting, out-of-context, and latency-cost scenarios.
- Built retrieval evaluation with Hit Rate and MRR based on expected document ids.
- Added an async benchmark runner that records latency, token usage, estimated cost, judge scores, and pass/fail status.
- Implemented a two-judge consensus engine with agreement rate and conservative conflict handling.
- Added regression release-gate logic comparing baseline and candidate metrics.

## Technical Depth
- MRR is useful because it rewards retrieval systems that rank the first relevant document near the top, not just anywhere in the result list.
- Agreement rate helps detect when judge decisions are unstable across rubrics or model perspectives.
- Cost and quality have to be evaluated together: a more expensive benchmark is only justified when it catches meaningful regressions.

## Lessons Learned
- Retrieval metrics should be measured before generation quality, because wrong context can make even a strong generator fail.
- Hard cases need explicit expected behavior, especially for refusal and ambiguity handling.
- Deterministic offline evaluators are useful for CI and release gates, even when later production runs use external LLM judges.
