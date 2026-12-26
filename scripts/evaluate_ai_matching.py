
"""
HireFlow AI - Actual Matching Agent Evaluation

Evaluates criterion-level matching using:
1. Existing hybrid evidence retrieval.
2. Existing Azure Matching Agent.
3. Human-reviewed reference labels.

Resume parsing is deliberately skipped because the dataset
contains pre-annotated candidate profiles.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    ROOT
    / "docs"
    / "testing"
    / "matching_agent_dataset.json"
)

OUTPUT_PATH = (
    ROOT
    / "docs"
    / "testing"
    / "matching_agent_evaluation_results.json"
)

# Make imports work when launched from scripts/
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# --------------------------------------------------
# 2. EXISTING PROJECT IMPORTS
# --------------------------------------------------

from hireflow.agents.matching_agent import (
    build_criteria,
    match_candidate,
)

from hireflow.services.retrieval import retrieve_evidence

from hireflow.schemas.resumes import (
    ResumeProfile,
    validate_profile,
)

from hireflow.core.azure import safe_error


VALID_STATUSES = (
    "supported",
    "partial",
    "unverified",
    "contradicted",
)


# --------------------------------------------------
# 3. LOAD AND VALIDATE DATASET
# --------------------------------------------------

def load_and_validate_dataset():

    if not DATASET_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with DATASET_PATH.open(
        "r",
        encoding="utf-8"
    ) as file:

        dataset = json.load(file)

    cases = dataset.get("cases")

    if not isinstance(cases, list) or not cases:
        raise ValueError(
            "Dataset must contain a non-empty cases array."
        )

    prepared = []
    seen_case_ids = set()

    for position, case in enumerate(cases, start=1):

        if not isinstance(case, dict):
            raise ValueError(
                f"Case {position} must be an object."
            )

        case_id = str(case.get("case_id", "")).strip()

        if not case_id:
            raise ValueError(
                f"Case {position} is missing case_id."
            )

        if case_id in seen_case_ids:
            raise ValueError(
                f"Duplicate case_id: {case_id}"
            )

        seen_case_ids.add(case_id)

        job = case.get("job")
        blocks = case.get("blocks")
        expected = case.get("expected_assessments")

        if not isinstance(job, dict):
            raise ValueError(
                f"{case_id}: job must be an object."
            )

        if not isinstance(job.get("required_skills"), list):
            raise ValueError(
                f"{case_id}: required_skills must be an array."
            )

        if not isinstance(
            job.get("preferred_skills", []),
            list
        ):
            raise ValueError(
                f"{case_id}: preferred_skills must be an array."
            )

        experience = job.get("experience")

        if (
            type(experience) not in (int, float)
            or experience < 0
        ):
            raise ValueError(
                f"{case_id}: experience must be non-negative."
            )

        if not isinstance(blocks, list) or not blocks:
            raise ValueError(
                f"{case_id}: blocks must be a non-empty array."
            )

        source_ids = set()

        for block in blocks:

            if not isinstance(block, dict):
                raise ValueError(
                    f"{case_id}: invalid source block."
                )

            source_id = str(block.get("id", "")).strip()
            source_text = block.get("text")

            if not source_id or not isinstance(source_text, str):
                raise ValueError(
                    f"{case_id}: every block needs an id and text."
                )

            if not source_text.strip():
                raise ValueError(
                    f"{case_id}: source text cannot be empty."
                )

            if source_id in source_ids:
                raise ValueError(
                    f"{case_id}: duplicate source ID {source_id}."
                )

            source_ids.add(source_id)

        # Validate candidate profile with existing Pydantic schema.
        profile = ResumeProfile.model_validate(
            case.get("profile")
        )

        # Verify that profile evidence exists in original source blocks.
        validate_profile(profile, blocks)

        # Generate criteria using the real project function.
        criteria = build_criteria(job)

        if not criteria:
            raise ValueError(
                f"{case_id}: no matching criteria were generated."
            )

        if not isinstance(expected, dict):
            raise ValueError(
                f"{case_id}: expected_assessments must be an object."
            )

        expected_ids = {
            item["id"] for item in criteria
        }

        if set(expected) != expected_ids:

            missing = sorted(
                expected_ids - set(expected)
            )

            extra = sorted(
                set(expected) - expected_ids
            )

            raise ValueError(
                f"{case_id}: expected criteria mismatch. "
                f"Missing={missing}; Extra={extra}"
            )

        invalid = {
            key: value
            for key, value in expected.items()
            if value not in VALID_STATUSES
        }

        if invalid:
            raise ValueError(
                f"{case_id}: invalid reference labels: {invalid}"
            )

        prepared.append({
            "case_id": case_id,
            "candidate_id": str(
                case.get("candidate_id", "unknown")
            ),
            "job": job,
            "blocks": blocks,
            "profile": profile,
            "criteria": criteria,
            "expected": expected,
        })

    return dataset, prepared


# --------------------------------------------------
# 4. CALCULATE CLASSIFICATION METRICS
# --------------------------------------------------

def calculate_metrics(expected, predicted):

    if len(expected) != len(predicted) or not expected:

        return {
            "count": len(expected),
            "accuracy": None,
            "per_status": {},
            "macro_precision": None,
            "macro_recall": None,
            "macro_f1": None,
        }

    per_status = {}

    precision_values = []
    recall_values = []
    f1_values = []

    for label in VALID_STATUSES:

        tp = sum(
            gold == label and pred == label
            for gold, pred in zip(expected, predicted)
        )

        fp = sum(
            gold != label and pred == label
            for gold, pred in zip(expected, predicted)
        )

        fn = sum(
            gold == label and pred != label
            for gold, pred in zip(expected, predicted)
        )

        support = sum(
            gold == label for gold in expected
        )

        precision = (
            tp / (tp + fp)
            if tp + fp else 0.0
        )

        recall = (
            tp / (tp + fn)
            if tp + fn else 0.0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        per_status[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": support,
        }

        # Average only across labels present in reference data.
        if support > 0:
            precision_values.append(precision)
            recall_values.append(recall)
            f1_values.append(f1)

    correct = sum(
        gold == pred
        for gold, pred in zip(expected, predicted)
    )

    return {
        "count": len(expected),
        "correct": correct,
        "accuracy": round(correct / len(expected), 4),
        "per_status": per_status,

        "macro_precision": round(
            sum(precision_values) / len(precision_values), 4
        ) if precision_values else 0.0,

        "macro_recall": round(
            sum(recall_values) / len(recall_values), 4
        ) if recall_values else 0.0,

        "macro_f1": round(
            sum(f1_values) / len(f1_values), 4
        ) if f1_values else 0.0,

        "macro_average_note": (
            "Macro averages use statuses present in reference labels."
        ),
    }


# --------------------------------------------------
# 5. RUN ACTUAL MATCHING AGENT
# --------------------------------------------------

def run_evaluation():

    dataset, cases = load_and_validate_dataset()

    expected_all = []
    predicted_all = []

    case_reports = []

    total_matcher_tokens = 0
    failed_cases = 0

    print("\n===============================================")
    print(" HIREFLOW AI - ACTUAL MATCHING AGENT EVALUATION")
    print("===============================================")

    print(
        f"Dataset: {dataset.get('dataset_name', DATASET_PATH.name)}"
    )

    print(f"Total cases: {len(cases)}")

    print(
        "Using Azure embeddings and configured MATCHER deployment."
    )

    print(
        "Resume parsing is skipped; profiles are pre-annotated."
    )

    for index, case in enumerate(cases, start=1):

        case_id = case["case_id"]

        print(
            f"\n[{index}/{len(cases)}] Evaluating {case_id}..."
        )

        try:

            # Step A: Retrieve evidence using existing hybrid retrieval.
            retrieved, retrieval_metadata = retrieve_evidence(
                case["blocks"],
                case["criteria"],
            )

            # Step B: Execute actual AI matching agent.
            result, matcher_metadata, criteria = match_candidate(
                case["job"],
                case["profile"].model_dump(),
                case["blocks"],
                retrieved,
            )

            actual = {
                item.criterion_id: item.status
                for item in result.assessments
            }

            expected = case["expected"]

            comparisons = []

            for criterion in criteria:

                criterion_id = criterion["id"]

                gold = expected[criterion_id]
                prediction = actual[criterion_id]

                expected_all.append(gold)
                predicted_all.append(prediction)

                comparisons.append({
                    "criterion_id": criterion_id,
                    "criterion": criterion["label"],
                    "expected": gold,
                    "predicted": prediction,
                    "correct": gold == prediction,
                })

            tokens_used = matcher_metadata.get("tokens") or 0

            total_matcher_tokens += tokens_used

            correct_count = sum(
                item["correct"] for item in comparisons
            )

            case_status = (
                "PASS"
                if correct_count == len(comparisons)
                else "MISMATCH"
            )

            print(
                f"  {case_status}: "
                f"{correct_count}/{len(comparisons)} criteria match"
            )

            case_reports.append({
                "case_id": case_id,
                "candidate_id": case["candidate_id"],
                "status": case_status,
                "comparisons": comparisons,
                "limitations": result.limitations,
                "retrieval": retrieval_metadata,

                "matcher": {
                    "deployment": matcher_metadata.get("deployment"),
                    "model": matcher_metadata.get("model"),
                    "tokens": tokens_used,
                    "validation_attempts": (
                        matcher_metadata.get("validation_attempts")
                    ),
                },
            })

        except Exception as error:

            failed_cases += 1

            message = safe_error(error)

            print(f"  FAILED: {message}")

            case_reports.append({
                "case_id": case_id,
                "candidate_id": case["candidate_id"],
                "status": "FAILED",
                "error": message,
            })

            # Avoid repeating API calls after a runtime/provider failure.
            break

    # Calculate metrics from completed assessments.
    metrics = calculate_metrics(
        expected_all,
        predicted_all,
    )

    report = {
        "dataset_name": dataset.get(
            "dataset_name",
            DATASET_PATH.name,
        ),

        "dataset_version": dataset.get("version"),

        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "evaluation_scope": (
            "Matching agent and evidence retrieval using "
            "pre-annotated candidate profiles. "
            "Resume parsing is excluded."
        ),

        "completed_cases": sum(
            item["status"] != "FAILED"
            for item in case_reports
        ),

        "total_cases": len(cases),
        "failed_cases": failed_cases,
        "total_matcher_tokens": total_matcher_tokens,

        "metrics": metrics,
        "case_results": case_reports,

        "limitations": [
            "Small synthetic dataset.",
            "Reference labels need independent human review.",
            "Results do not establish real-world hiring validity.",
            "Criterion classification is not a candidate ranking.",
            "Resume parsing is not evaluated by this script.",
        ],
    }

    # Save machine-readable evaluation report.
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_PATH.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Final terminal summary.
    print("\n===============================================")
    print(" OVERALL MATCHING AGENT RESULTS")
    print("===============================================")

    print(
        f"Completed cases: "
        f"{report['completed_cases']}/{len(cases)}"
    )

    print(f"Failed cases: {failed_cases}")

    if metrics["count"]:

        print(
            f"Criterion assessments: {metrics['count']}"
        )

        print(
            f"Accuracy: {metrics['accuracy']:.4f}"
        )

        print(
            f"Macro Precision: {metrics['macro_precision']:.4f}"
        )

        print(
            f"Macro Recall: {metrics['macro_recall']:.4f}"
        )

        print(
            f"Macro F1-score: {metrics['macro_f1']:.4f}"
        )

    else:
        print("No completed assessments. Metrics unavailable.")

    print(
        f"Matcher tokens reported: {total_matcher_tokens}"
    )

    print(f"\nReport saved: {OUTPUT_PATH}")

    return 1 if failed_cases or not metrics["count"] else 0


# --------------------------------------------------
# 6. MAIN
# --------------------------------------------------

def main():

    try:
        raise SystemExit(run_evaluation())

    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:

        print(
            f"\nEvaluation setup error: {error}"
        )

        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
