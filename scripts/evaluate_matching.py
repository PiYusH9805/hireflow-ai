
import csv
import math
from pathlib import Path
from collections import defaultdict


# Project paths
ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    ROOT / "docs" / "testing" / "evaluation_dataset.csv"
)

TOP_K = 3
RELEVANCE_THRESHOLD = 2


def calculate_skill_score(required_skills, candidate_skills):
    """Calculate a simple keyword-overlap baseline score."""

    required = {
        skill.strip().lower()
        for skill in required_skills.split()
        if skill.strip()
    }

    candidate = {
        skill.strip().lower()
        for skill in candidate_skills.split()
        if skill.strip()
    }

    if not required:
        return 0.0

    matched = required.intersection(candidate)

    return len(matched) / len(required)


def precision_recall_f1(actual, predicted):
    """Calculate binary classification metrics."""

    true_positive = sum(
        1 for a, p in zip(actual, predicted) if a == 1 and p == 1
    )

    false_positive = sum(
        1 for a, p in zip(actual, predicted) if a == 0 and p == 1
    )

    false_negative = sum(
        1 for a, p in zip(actual, predicted) if a == 1 and p == 0
    )

    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive else 0.0
    )

    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return precision, recall, f1


def dcg(relevance_scores, k):
    """Calculate Discounted Cumulative Gain."""

    return sum(
        (2 ** relevance - 1) / math.log2(index + 2)
        for index, relevance in enumerate(relevance_scores[:k])
    )


def ndcg_at_k(actual_relevance, predicted_order, k):
    """Calculate Normalized Discounted Cumulative Gain."""

    ideal = sorted(actual_relevance, reverse=True)[:k]

    predicted = [
        actual_relevance[index]
        for index in predicted_order[:k]
    ]

    ideal_dcg = dcg(ideal, k)

    if ideal_dcg == 0:
        return 0.0

    return dcg(predicted, k) / ideal_dcg


def load_dataset():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with DATASET_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        required_columns = {
            "job_id",
            "candidate_id",
            "required_skills",
            "candidate_skills",
            "expected_relevance",
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                "Dataset is missing required columns."
            )

        rows = list(reader)

    if not rows:
        raise ValueError("Dataset is empty.")

    return rows


def evaluate():
    rows = load_dataset()

    jobs = defaultdict(list)

    for row in rows:
        job_id = row["job_id"]

        expected = int(row["expected_relevance"])

        if expected < 0 or expected > 3:
            raise ValueError(
                f"Invalid relevance score for {row['candidate_id']}"
            )

        score = calculate_skill_score(
            row["required_skills"],
            row["candidate_skills"],
        )

        jobs[job_id].append({
            "candidate_id": row["candidate_id"],
            "expected": expected,
            "predicted_score": score,
        })

    all_actual = []
    all_predicted = []

    ndcg_values = []

    print("\n======================================")
    print(" HIREFLOW AI MATCHING EVALUATION")
    print("======================================")

    print("\nNOTE: This is a keyword-overlap baseline.")
    print("It does NOT evaluate the actual AI agent yet.\n")

    for job_id, candidates in jobs.items():

        # Rank candidates by baseline score
        ranked = sorted(
            candidates,
            key=lambda item: item["predicted_score"],
            reverse=True,
        )

        actual = [
            1 if item["expected"] >= RELEVANCE_THRESHOLD else 0
            for item in candidates
        ]

        predicted = [
            1 if item["predicted_score"] >= 0.5 else 0
            for item in candidates
        ]

        all_actual.extend(actual)
        all_predicted.extend(predicted)

        # Ranking evaluation
        ideal_relevance = [
            item["expected"] for item in candidates
        ]

        candidate_indices = {
            item["candidate_id"]: index
            for index, item in enumerate(candidates)
        }

        predicted_order = [
            candidate_indices[item["candidate_id"]]
            for item in ranked
        ]

        ndcg = ndcg_at_k(
            ideal_relevance,
            predicted_order,
            TOP_K,
        )

        ndcg_values.append(ndcg)

        print(f"\nJob: {job_id}")
        print("-" * 40)

        for rank, item in enumerate(ranked, start=1):
            print(
                f"{rank}. {item['candidate_id']} | "
                f"Baseline score: {item['predicted_score']:.2f} | "
                f"Expected relevance: {item['expected']}"
            )

        print(f"NDCG@{TOP_K}: {ndcg:.4f}")

    precision, recall, f1 = precision_recall_f1(
        all_actual,
        all_predicted,
    )

    print("\n======================================")
    print(" OVERALL RESULTS")
    print("======================================")

    print(f"Total candidates: {len(all_actual)}")
    print(f"Total jobs: {len(jobs)}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print(f"F1-score: {f1:.4f}")

    mean_ndcg = (
        sum(ndcg_values) / len(ndcg_values)
        if ndcg_values else 0.0
    )

    print(f"NDCG@{TOP_K}: {mean_ndcg:.4f}")

    print("\nEvaluation completed.")


if __name__ == "__main__":
    try:
        evaluate()
    except (ValueError, FileNotFoundError) as error:
        print(f"\nEvaluation error: {error}")
        raise SystemExit(1)
