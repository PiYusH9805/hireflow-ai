# HireFlow AI — Matching Evaluation Plan

## 1. Objective

Evaluate the quality, consistency and evidence reliability of the HireFlow AI Candidate Matching Agent.

The goal is to determine whether candidate evaluations are supported by relevant resume evidence and job-specific requirements.

## 2. Evaluation Dataset

Create a small manually reviewed dataset using synthetic candidate resumes and synthetic job descriptions.

Initial target:
- 5 synthetic job descriptions.
- 20 synthetic candidate profiles.
- Multiple skill and experience combinations.
- Both matching and non-matching examples.
- Missing and ambiguous information examples.

Do not use real candidate personal information without appropriate authorization.

## 3. Evaluation Criteria

Evaluate the following:

1. Required skill coverage.
2. Preferred skill coverage.
3. Relevant experience.
4. Evidence accuracy.
5. Missing information detection.
6. Consistency across repeated evaluations.

## 4. Reference Evaluation

For every candidate-job pair:

- A human reviewer defines the expected criterion-level assessment.
- Record the evidence supporting each criterion.
- Record missing or uncertain information.
- Compare the AI-generated assessment against the human-reviewed reference.

Human reference labels must be prepared before evaluating model results.

## 5. Metrics

Measure the following where the dataset supports them:

### Classification metrics
- Precision
- Recall
- F1-score

### Ranking metrics
- Precision@K
- Recall@K
- NDCG@K, when suitable relevance labels exist.

### Evidence metrics
- Evidence support rate.
- Unsupported claim rate.
- Missing evidence detection rate.

### Operational metrics
- Processing success rate.
- Median processing time.
- Failure rate.
- Azure token usage and estimated cost, where available.

## 6. Safety Requirements

- Do not use protected characteristics for candidate evaluation.
- Do not infer personality or suitability from unrelated personal information.
- Do not treat an AI recommendation as a final hiring decision.
- Require human review.
- Record uncertainty and missing evidence.

## 7. Results

No benchmark results have been collected yet.

| Metric | Result |
|---|---|
| Precision | Pending |
| Recall | Pending |
| F1-score | Pending |
| Evidence support rate | Pending |
| Unsupported claim rate | Pending |
| Processing success rate | Pending |

## 8. Limitations

- A small synthetic dataset cannot establish real-world recruitment accuracy.
- Results may vary across model deployments.
- Human reference labels may contain reviewer disagreement.
- Evidence validation does not guarantee correct interpretation.
- Larger representative datasets are needed for stronger conclusions.

## 9. Completion Criteria

- [ ] Synthetic evaluation dataset prepared.
- [ ] Human reference labels completed.
- [ ] Matching results collected.
- [ ] Evaluation metrics calculated.
- [ ] Errors and limitations documented.
- [ ] Evaluation report completed.