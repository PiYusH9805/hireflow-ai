
"""
HireFlow AI - Resume Parsing Quality Evaluation

Uses the actual Resume Parsing Agent and compares its
structured output against manually reviewed synthetic facts.

Metrics:
- Fact Precision
- Fact Recall
- Fact F1-score
- Category-wise extraction results
- Missing expected facts
- Unexpected extracted facts for manual review

This script does not modify the application's database.
"""

import json
import re
import sys
import unicodedata

from datetime import datetime, timezone
from pathlib import Path


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    ROOT
    / "docs"
    / "testing"
    / "resume_parsing_dataset.json"
)

OUTPUT_PATH = (
    ROOT
    / "docs"
    / "testing"
    / "resume_parsing_evaluation_results.json"
)

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# --------------------------------------------------
# 2. EXISTING PROJECT IMPORTS
# --------------------------------------------------

from hireflow.agents.resume_agent import parse_resume
from hireflow.core.azure import safe_error


# --------------------------------------------------
# 3. CONSTANTS
# --------------------------------------------------

VALID_CATEGORIES = {
    "skill",
    "experience",
    "education",
    "project",
    "certification",
}


# --------------------------------------------------
# 4. TEXT NORMALIZATION
# --------------------------------------------------

def normalize_text(value):
    """Normalize text for case-insensitive phrase comparison."""

    value = unicodedata.normalize("NFKC", str(value))
    value = value.casefold()

    tokens = re.findall(r"[a-z0-9]+", value)

    return " ".join(tokens)


def contains_phrase(text, phrase):
    """Check whether a normalized phrase occurs in text."""

    normalized_text = normalize_text(text)
    normalized_phrase = normalize_text(phrase)

    if not normalized_phrase:
        return False

    return (
        f" {normalized_phrase} "
        in f" {normalized_text} "
    )


# --------------------------------------------------
# 5. LOAD AND VALIDATE DATASET
# --------------------------------------------------

def load_dataset():

    if not DATASET_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with DATASET_PATH.open(
        "r",
        encoding="utf-8-sig"
    ) as file:
        dataset = json.load(file)

    if not isinstance(dataset, dict):
        raise ValueError("Dataset must be a JSON object.")

    cases = dataset.get("cases")

    if not isinstance(cases, list) or not cases:
        raise ValueError(
            "Dataset must contain a non-empty cases array."
        )

    seen_ids = set()

    for case in cases:

        case_id = str(case.get("case_id", "")).strip()

        if not case_id:
            raise ValueError("A case is missing case_id.")

        if case_id in seen_ids:
            raise ValueError(
                f"Duplicate case ID: {case_id}"
            )

        seen_ids.add(case_id)

        blocks = case.get("blocks")
        expected = case.get("expected_facts")

        if not isinstance(blocks, list) or not blocks:
            raise ValueError(
                f"{case_id}: blocks must be a non-empty list."
            )

        if not isinstance(expected, list):
            raise ValueError(
                f"{case_id}: expected_facts must be a list."
            )

        source_map = {}

        for block in blocks:

            source_id = block.get("id")
            source_text = block.get("text")

            if (
                not isinstance(source_id, str)
                or not source_id.strip()
                or not isinstance(source_text, str)
                or not source_text.strip()
            ):
                raise ValueError(
                    f"{case_id}: invalid source block."
                )

            if source_id in source_map:
                raise ValueError(
                    f"{case_id}: duplicate source ID {source_id}."
                )

            source_map[source_id] = source_text

        # Validate every manually specified expected fact.
        for position, fact in enumerate(expected, start=1):

            if fact.get("category") not in VALID_CATEGORIES:
                raise ValueError(
                    f"{case_id}: invalid category in fact {position}."
                )

            canonical = fact.get("canonical")
            aliases = fact.get("aliases")
            source_id = fact.get("source_id")
            source_quote = fact.get("source_quote")

            if not isinstance(canonical, str) or not canonical.strip():
                raise ValueError(
                    f"{case_id}: fact {position} has no canonical value."
                )

            if (
                not isinstance(aliases, list)
                or not aliases
                or not all(
                    isinstance(alias, str) and alias.strip()
                    for alias in aliases
                )
            ):
                raise ValueError(
                    f"{case_id}: fact {position} has invalid aliases."
                )

            if source_id not in source_map:
                raise ValueError(
                    f"{case_id}: fact {position} has an unknown source ID."
                )

            if (
                not isinstance(source_quote, str)
                or not source_quote.strip()
                or source_quote not in source_map[source_id]
            ):
                raise ValueError(
                    f"{case_id}: reference quote for fact "
                    f"{position} does not match the original source."
                )

        forbidden = case.get("must_not_infer_categories", [])

        if (
            not isinstance(forbidden, list)
            or not set(forbidden).issubset(VALID_CATEGORIES)
        ):
            raise ValueError(
                f"{case_id}: invalid must_not_infer_categories."
            )

    return dataset, cases


# --------------------------------------------------
# 6. CONVERT PROFILE TO SIMPLE DATA
# --------------------------------------------------

def serialize_profile(profile):

    extracted = []

    for fact in profile.facts:

        extracted.append({
            "category": fact.category,
            "statement": fact.statement,
            "evidence": [
                {
                    "source_id": evidence.source_id,
                    "quote": evidence.quote,
                }
                for evidence in fact.evidence
            ],
        })

    return extracted


# --------------------------------------------------
# 7. MATCH EXTRACTED FACTS WITH REFERENCE FACTS
# --------------------------------------------------

def fact_matches(expected, predicted):

    if expected["category"] != predicted["category"]:
        return False

    expected_source = expected["source_id"]

    predicted_sources = {
        evidence["source_id"]
        for evidence in predicted["evidence"]
    }

    # A fact must cite the source specified by the reference.
    if expected_source not in predicted_sources:
        return False

    # Match against the extracted statement.
    statement = predicted["statement"]

    aliases = [
        expected["canonical"],
        *expected["aliases"],
    ]

    return any(
        contains_phrase(statement, alias)
        for alias in aliases
    )


# --------------------------------------------------
# 8. CALCULATE EXTRACTION METRICS
# --------------------------------------------------

def calculate_metrics(expected, predicted):

    category_results = {}

    total_tp = 0
    total_fp = 0
    total_fn = 0

    for category in sorted(VALID_CATEGORIES):

        gold = [
            item for item in expected
            if item["category"] == category
        ]

        actual = [
            item for item in predicted
            if item["category"] == category
        ]

        # Track how many expected facts were matched.
        matched_expected = set()

        # One extracted record can contain more than one expected
        # item, for example a combined skills statement.
        false_positive_count = 0

        for item in actual:

            matching_indices = {
                index
                for index, expected_item in enumerate(gold)
                if fact_matches(expected_item, item)
            }

            new_matches = (
                matching_indices - matched_expected
            )

            if new_matches:
                matched_expected.update(new_matches)
            else:
                # Duplicate or unmatched extracted fact.
                false_positive_count += 1

        tp = len(matched_expected)
        fn = len(gold) - tp
        fp = false_positive_count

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

        category_results[category] = {
            "expected_count": len(gold),
            "extracted_count": len(actual),
            "matched_expected": tp,
            "missing_expected": fn,
            "unmatched_or_duplicate_extractions": fp,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }

        total_tp += tp
        total_fp += fp
        total_fn += fn

    precision = (
        total_tp / (total_tp + total_fp)
        if total_tp + total_fp else 0.0
    )

    recall = (
        total_tp / (total_tp + total_fn)
        if total_tp + total_fn else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    supported_categories = [
        item for item in category_results.values()
        if item["expected_count"] > 0
    ]

    macro_f1 = (
        sum(item["f1"] for item in supported_categories)
        / len(supported_categories)
        if supported_categories else 0.0
    )

    return {
        "expected_facts": total_tp + total_fn,
        "matched_facts": total_tp,
        "missing_facts": total_fn,
        "unmatched_or_duplicate_extractions": total_fp,

        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "macro_f1": round(macro_f1, 4),

        "categories": category_results,
    }


# --------------------------------------------------
# 9. IDENTIFY UNMATCHED EXTRACTIONS
# --------------------------------------------------

def identify_unmatched(expected, predicted):

    unmatched = []

    for predicted_fact in predicted:

        matched = any(
            fact_matches(expected_fact, predicted_fact)
            for expected_fact in expected
        )

        if not matched:

            unmatched.append({
                "category": predicted_fact["category"],
                "statement": predicted_fact["statement"],
                "evidence": predicted_fact["evidence"],
                "review_note": (
                    "This extraction did not match the current "
                    "reference aliases. Manual review is required; "
                    "it is not automatically a hallucination."
                ),
            })

    return unmatched


# --------------------------------------------------
# 10. EVALUATE ONE RESUME
# --------------------------------------------------

def evaluate_case(case):

    case_id = case["case_id"]

    # Actual Azure Resume Parsing Agent.
    profile, metadata = parse_resume(
        case["blocks"]
    )

    # The existing parse_resume implementation already calls
    # validate_profile(), which checks evidence source IDs and quotes.
    predicted = serialize_profile(profile)

    expected = case["expected_facts"]

    metrics = calculate_metrics(
        expected,
        predicted,
    )

    unmatched = identify_unmatched(
        expected,
        predicted,
    )

    forbidden_categories = set(
        case.get("must_not_infer_categories", [])
    )

    forbidden_findings = [
        {
            "category": item["category"],
            "statement": item["statement"],
        }
        for item in predicted
        if item["category"] in forbidden_categories
    ]

    matched_all = (
        metrics["missing_facts"] == 0
        and metrics["unmatched_or_duplicate_extractions"] == 0
        and not forbidden_findings
    )

    return {
        "case_id": case_id,
        "status": "PASS" if matched_all else "REVIEW_REQUIRED",

        "metrics": metrics,

        "model": {
            "deployment": metadata.get("deployment"),
            "model": metadata.get("model"),
            "tokens": metadata.get("tokens"),
        },

        "evidence_validation": {
            "passed": True,
            "explanation": (
                "The existing ResumeProfile validator accepted "
                "all returned evidence references and quotes."
            ),
        },

        "parser_uncertainties": list(profile.uncertainties),

        "missing_expected_facts": [
            item
            for item in expected
            if not any(
                fact_matches(item, predicted_fact)
                for predicted_fact in predicted
            )
        ],

        "unmatched_extractions_for_manual_review": unmatched,

        "forbidden_category_findings": forbidden_findings,

        "extracted_facts": predicted,
    }


# --------------------------------------------------
# 11. MAIN EVALUATION
# --------------------------------------------------

def run_evaluation():

    dataset, cases = load_dataset()

    results = []

    total_tokens = 0
    failed_cases = 0

    print("\n===============================================")
    print(" HIREFLOW AI - RESUME PARSING EVALUATION")
    print("===============================================")

    print(
        f"Dataset: {dataset.get('dataset_name', DATASET_PATH.name)}"
    )

    print(f"Total cases: {len(cases)}")

    print("Running the actual Azure Resume Parsing Agent.")

    for index, case in enumerate(cases, start=1):

        print(
            f"\n[{index}/{len(cases)}] "
            f"Evaluating {case['case_id']}..."
        )

        try:

            case_result = evaluate_case(case)

            tokens = case_result["model"].get("tokens") or 0
            total_tokens += tokens

            metrics = case_result["metrics"]

            print(
                f"  {case_result['status']}: "
                f"{metrics['matched_facts']}/"
                f"{metrics['expected_facts']} expected facts matched"
            )

            print(
                f"  Precision: {metrics['precision']:.4f} | "
                f"Recall: {metrics['recall']:.4f} | "
                f"F1: {metrics['f1']:.4f}"
            )

            results.append(case_result)

        except Exception as error:

            failed_cases += 1

            print(
                f"  FAILED: {safe_error(error)}"
            )

            results.append({
                "case_id": case["case_id"],
                "status": "FAILED",
                "error": safe_error(error),
            })

            # Stop after a provider/processing failure to avoid
            # repeatedly calling Azure when configuration is broken.
            break

    # Aggregate only successfully evaluated cases.
    completed = [
        item for item in results
        if item["status"] != "FAILED"
    ]

    expected_total = sum(
        item["metrics"]["expected_facts"]
        for item in completed
    )

    matched_total = sum(
        item["metrics"]["matched_facts"]
        for item in completed
    )

    missing_total = sum(
        item["metrics"]["missing_facts"]
        for item in completed
    )

    unmatched_total = sum(
        item["metrics"]["unmatched_or_duplicate_extractions"]
        for item in completed
    )

    precision = (
        matched_total / (matched_total + unmatched_total)
        if matched_total + unmatched_total else 0.0
    )

    recall = (
        matched_total / expected_total
        if expected_total else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    category_results = {}

    for category in sorted(VALID_CATEGORIES):

        category_cases = [
            item["metrics"]["categories"][category]
            for item in completed
        ]

        expected_count = sum(
            item["expected_count"]
            for item in category_cases
        )

        tp = sum(
            item["matched_expected"]
            for item in category_cases
        )

        fp = sum(
            item["unmatched_or_duplicate_extractions"]
            for item in category_cases
        )

        fn = sum(
            item["missing_expected"]
            for item in category_cases
        )

        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        category_f1 = (
            2 * p * r / (p + r)
            if p + r else 0.0
        )

        category_results[category] = {
            "expected_count": expected_count,
            "matched": tp,
            "missing": fn,
            "unmatched_extractions": fp,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(category_f1, 4),
        }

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
            "Actual Resume Parsing Agent evaluated against "
            "synthetic, manually specified expected facts."
        ),

        "total_cases": len(cases),
        "completed_cases": len(completed),
        "failed_cases": failed_cases,

        "total_expected_facts": expected_total,
        "matched_expected_facts": matched_total,
        "missing_expected_facts": missing_total,
        "unmatched_extractions": unmatched_total,

        "metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "categories": category_results,
        },

        "total_parser_tokens": total_tokens,

        "case_results": results,

        "limitations": [
            "Small synthetic dataset.",
            "Reference facts and aliases require independent human review.",
            "Alias-based matching may miss valid paraphrases.",
            "Unmatched extractions require manual review and are not automatically hallucinations.",
            "Evidence citation validation does not prove semantic correctness.",
            "Results do not establish real-world resume parsing accuracy.",
        ],
    }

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

    print("\n===============================================")
    print(" OVERALL RESUME PARSING RESULTS")
    print("===============================================")

    print(
        f"Completed cases: {len(completed)}/{len(cases)}"
    )

    print(f"Failed cases: {failed_cases}")

    print(f"Expected facts: {expected_total}")

    print(f"Matched facts: {matched_total}")

    print(f"Missing facts: {missing_total}")

    print(f"Unmatched extractions: {unmatched_total}")

    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print(f"F1-score: {f1:.4f}")

    print(f"Parser tokens reported: {total_tokens}")

    print(f"\nReport saved: {OUTPUT_PATH}")

    return (
        1
        if failed_cases or not completed
        else 0
    )


# --------------------------------------------------
# 12. ENTRY POINT
# --------------------------------------------------

def main():

    try:
        raise SystemExit(run_evaluation())

    except (
        FileNotFoundError,
        ValueError,
        json.JSONDecodeError,
    ) as error:

        print(f"\nEvaluation setup error: {error}")

        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
