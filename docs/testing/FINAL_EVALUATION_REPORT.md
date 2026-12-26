
# HireFlow AI — Final Evaluation Report

**Project:** AI-Powered Agentic Recruitment & Hiring Automation  
**Evaluation Date:** 25 November 2026  
**Evaluation Phase:** Phase 9 — Testing and Evaluation  
**Evaluation Status:** Completed with documented limitations

---

## 1. Executive Summary

HireFlow AI is an AI-assisted recruitment application that supports job management, resume processing, candidate-job matching, interview preparation and recruiter-supervised workflows.

Phase 9 evaluated the application through automated software tests, a keyword-based matching baseline, actual AI matching evaluation, resume parsing evaluation and additional security regression tests.

The evaluation used synthetic candidate and job data. Results demonstrate that the implemented components can be tested through repeatable evaluation scripts.

These results do not establish real-world recruitment accuracy or hiring validity.

## 2. Automated Software Testing

The project automated test suite was executed using Python unittest.

Command:

```powershell
python -m unittest discover -s tests -v
```

Reported result:

| Metric | Result |
|---|---:|
| Total tests | 59 |
| Passed | 59 |
| Failed | 0 |
| Status | PASS |

The test suite covers application workflows, scheduling, source references, validation, UI behaviour, voice processing and security-related regression cases.

## 3. Release Security Audit

The release security audit was executed using:

```powershell
python scripts/audit_release.py
```

Reported checks:

| Check | Result |
|---|---|
| Required .gitignore rules | PASS |
| Tracked sensitive files | PASS |
| Local .env ignored | PASS |
| Recognized hardcoded secret patterns | PASS |

These checks are a basic release hygiene audit. They do not constitute a complete security assessment.

Azure credentials must be managed separately and must never be committed to the repository.

## 4. Keyword-Based Matching Baseline

The initial keyword-based matching evaluation used:

- 2 synthetic job descriptions.
- 5 candidate profiles.
- 10 candidate-job pairs.

Reported results:

| Metric | Result |
|---|---:|
| Precision | 1.0000 |
| Recall | 0.8333 |
| F1-score | 0.9091 |
| NDCG@3 | 0.9797 |

The baseline uses keyword overlap and is not an AI model evaluation.

## 5. Actual AI Matching Evaluation

The actual matching evaluation uses the existing evidence retrieval and candidate matching components.

The workflow includes:

1. Loading synthetic candidate profiles.
2. Building job-specific criteria.
3. Retrieving supporting evidence.
4. Calling the Matching Agent.
5. Comparing predicted criterion statuses with reference labels.
6. Calculating classification metrics.

### Latest reported results

| Metric | Result |
|---|---:|
| Completed cases | 4 |
| Failed cases | 0 |
| Criterion assessments | 20 |
| Correct assessments | 19 |
| Accuracy | 0.9500 |
| Macro Precision | 0.8750 |
| Macro Recall | 0.9643 |
| Macro F1-score | 0.8974 |

One criterion-level mismatch remains in the latest reported evaluation.

This result must be reviewed before making stronger claims about matching quality.

### Matching limitations

- Only four synthetic candidate cases were evaluated.
- Reference labels require independent human review.
- A small dataset cannot establish generalization to real resumes.
- Criterion classification is not candidate ranking.
- The model can still misinterpret evidence or express uncertainty incorrectly.

## 6. Resume Parsing Evaluation

The Resume Parsing Agent was evaluated using three synthetic resumes containing manually specified expected facts.

### Latest reported results

| Metric | Result |
|---|---:|
| Total resumes | 3 |
| Completed cases | 3 |
| Failed cases | 0 |
| Expected facts | 19 |
| Matched facts | 17 |
| Missing expected facts | 2 |
| Unmatched extractions | 1 |
| Precision | 0.9444 |
| Recall | 0.8947 |
| F1-score | 0.9189 |

### Category-level evaluation

The evaluation dataset covers:

- Skills.
- Work experience.
- Education.
- Projects.
- Certifications.

The current aggregate metrics are based on alias-based fact matching.

Unmatched extractions require manual review. They are not automatically considered hallucinations.

### Parsing limitations

- The dataset contains only three synthetic resumes.
- The reference facts and aliases need independent verification.
- Alias matching may miss valid paraphrases.
- Evidence citation validation does not guarantee semantic correctness.
- Scanned resumes and OCR quality need separate evaluation.

## 7. Security and Reliability Testing

The additional security regression tests were included in the final 59-test run.

The tested areas include:

- Resume filename path traversal handling.
- Macro-enabled DOCX rejection.
- Encrypted PDF rejection.
- PDF page-limit validation.
- Malformed document handling.
- Resume schema validation.
- AI prompt safety requirements.
- Safe error handling.

All 59 reported automated tests passed.

Additional manual security review is still recommended before production deployment.

## 8. Overall Evaluation Summary

| Component | Result |
|---|---|
| Automated test suite | 59 tests passed |
| Release security audit | All reported checks passed |
| Keyword matching baseline | Completed |
| Actual AI matching evaluation | Completed; one mismatch remains |
| Resume parsing evaluation | Completed; two expected facts missing |
| Security regression testing | Included in passing test suite |

## 9. Human-in-the-Loop and Responsible AI

HireFlow AI is designed as a recruiter assistance system.

The AI must not independently make final hiring or rejection decisions.

Recruiters should be able to inspect:
- Original resume evidence.
- Extracted candidate information.
- Criterion-level assessments.
- Missing or uncertain evidence.
- AI-generated explanations.

Missing resume information must not automatically be interpreted as proof that a candidate lacks a qualification.

Protected characteristics and unrelated personal information must not be used to evaluate candidates.

## 10. Known Limitations

1. The evaluation datasets are small and synthetic.
2. AI matching still has a criterion-level mismatch.
3. Resume parsing missed two expected facts in the latest run.
4. Alias-based metric calculations have limitations.
5. Model results may vary across deployments and repeated runs.
6. Azure model usage may have costs and quota constraints.
7. Passing automated tests does not establish production readiness.
8. The current evaluation does not demonstrate real-world hiring fairness or accuracy.

## 11. Future Improvements

- Expand the synthetic evaluation dataset.
- Obtain independently reviewed reference labels.
- Improve evidence interpretation for ambiguous skills.
- Improve relevant experience calculations.
- Evaluate additional resume layouts and document formats.
- Add OCR evaluation for scanned documents.
- Test larger application volumes.
- Conduct additional authorization and privacy testing.
- Track model versions and evaluation configuration changes.

## 12. Conclusion

The reported results demonstrate that HireFlow AI has an implemented recruitment workflow with automated tests, evidence-based matching and resume parsing capabilities.

The project achieved 59 passing automated tests, completed its initial keyword baseline evaluation, and generated actual AI matching and resume parsing evaluation reports.

The current evaluation also identifies remaining limitations that should be addressed before making production or real-world accuracy claims.

Further validation on larger, representative and independently reviewed datasets is required.

---

**Phase 9 Status:** Evaluation executed and documented, with remaining model-quality limitations recorded.

**Next Phase:** Phase 10 — Deployment and Documentation.
