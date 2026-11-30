from pathlib import Path

import numpy as np
import pandas as pd
import argparse
import json
import sys

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)


# --------------------------------------------------
# 1. PATHS AND CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
ML_DIR = BASE_DIR / "ml"
REPORTS_DIR = BASE_DIR / "reports"

DATASET_PATH = ML_DIR / "dataset.csv"
METRICS_PATH = REPORTS_DIR / "metrics.csv"

ML_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

RANDOM_STATE = 42


# --------------------------------------------------
# 2. GENERATE SYNTHETIC TRAINING DATASET
# --------------------------------------------------

def generate_dataset():
    """
    Generate a synthetic dataset for demonstration.
    These records are not real Task Manager history.
    """

    rng = np.random.default_rng(RANDOM_STATE)

    records_count = 300

    data = pd.DataFrame({
        "commits_last_7d": rng.integers(0, 20, records_count),
        "review_delay_hours": rng.uniform(0, 48, records_count).round(2),
        "previous_test_failures": rng.integers(0, 6, records_count),
        "changed_files": rng.integers(1, 16, records_count),
        "coverage_percent": rng.uniform(55, 100, records_count).round(2)
    })

    # Synthetic probability of build failure
    risk_score = (
        -4.0
        + 0.12 * data["commits_last_7d"]
        + 0.035 * data["review_delay_hours"]
        + 0.75 * data["previous_test_failures"]
        + 0.20 * data["changed_files"]
        - 0.035 * (data["coverage_percent"] - 70)
    )

    probabilities = 1 / (1 + np.exp(-risk_score))

    data["build_failed"] = (
        rng.random(records_count) < probabilities
    ).astype(int)

    data.to_csv(DATASET_PATH, index=False)

    print("\n[1] Synthetic dataset generated")
    print(f"Records: {len(data)}")
    print(f"Build failures: {data['build_failed'].sum()}")
    print(f"Build successes: {(data['build_failed'] == 0).sum()}")
    print(f"Saved to: {DATASET_PATH}")

    return data


# --------------------------------------------------
# 3. BUILD RISK PREDICTION
# --------------------------------------------------

def train_build_risk_model(data):

    features = [
        "commits_last_7d",
        "review_delay_hours",
        "previous_test_failures",
        "changed_files",
        "coverage_percent"
    ]

    X = data[features]
    y = data["build_failed"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=RANDOM_STATE,
        stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        random_state=RANDOM_STATE,
        class_weight="balanced"
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    print("\n[2] BUILD RISK MODEL")
    print("--------------------------------")
    print(f"Accuracy:  {accuracy_score(y_test, predictions):.2f}")
    print(f"Precision: {precision_score(y_test, predictions, zero_division=0):.2f}")
    print(f"Recall:    {recall_score(y_test, predictions, zero_division=0):.2f}")
    print(f"F1-score:  {f1_score(y_test, predictions, zero_division=0):.2f}")
    print("Confusion matrix:")
    print(confusion_matrix(y_test, predictions))

    # Two demonstration scenarios, not actual project forecasts
    scenarios = pd.DataFrame([
        {
            "commits_last_7d": 2,
            "review_delay_hours": 1,
            "previous_test_failures": 0,
            "changed_files": 2,
            "coverage_percent": 90
        },
        {
            "commits_last_7d": 15,
            "review_delay_hours": 30,
            "previous_test_failures": 4,
            "changed_files": 12,
            "coverage_percent": 65
        }
    ])

    probabilities = model.predict_proba(scenarios)[:, 1]

    print("\nDemonstration predictions:")

    for index, probability in enumerate(probabilities, start=1):
        risk_level = (
            "HIGH" if probability >= 0.60
            else "MEDIUM" if probability >= 0.30
            else "LOW"
        )

        print(
            f"Scenario {index}: "
            f"failure probability = {probability:.2%}, "
            f"risk = {risk_level}"
        )

    return model


# --------------------------------------------------
# 4. TEST PRIORITIZATION
# --------------------------------------------------


def prioritize_tests():
    tests = [
        ("test_get_empty_tasks", 5, 1),
        ("test_create_task", 5, 0),
        ("test_get_task", 4, 0),
        ("test_update_task", 5, 0),
        ("test_delete_task", 5, 0),
        ("test_get_nonexistent_task", 3, 0),
        ("test_create_task_without_title", 4, 0),
        ("test_invalid_json", 4, 0),
        ("test_update_invalid_completed", 4, 0),
        ("test_sql_injection_protection", 5, 1)
    ]

    results = []

    for name, criticality, incident_flag in tests:
        priority_score = criticality * 0.65 + incident_flag * 0.35

        results.append({
            "test": name,
            "criticality": criticality,
            "observed_incident": incident_flag,
            "priority_score": round(priority_score, 2)
        })

    results.sort(
        key=lambda item: item["priority_score"],
        reverse=True
    )

    print("\n[3] TEST PRIORITIZATION")
    print("--------------------------------")

    for position, test in enumerate(results, start=1):
        print(
            f"{position}. {test['test']} "
            f"| score: {test['priority_score']}"
        )

    print(
        "\nNote: incident flags refer to tests affected "
        "by the same intentionally introduced SQL defect."
    )

    return results


def run_ci_analysis(model, scenario_name):
    """
    Run a controlled CI demonstration scenario.
    Scenario values are illustrative, not live repository metrics.
    """

    scenarios = {
        "low": {
            "commits_last_7d": 2,
            "review_delay_hours": 1,
            "previous_test_failures": 0,
            "changed_files": 2,
            "coverage_percent": 90
        },
        "high": {
            "commits_last_7d": 15,
            "review_delay_hours": 30,
            "previous_test_failures": 4,
            "changed_files": 12,
            "coverage_percent": 65
        }
    }

    scenario = pd.DataFrame([scenarios[scenario_name]])
    failure_probability = float(model.predict_proba(scenario)[0][1])

    if failure_probability >= 0.60:
        risk_level = "HIGH"
    elif failure_probability >= 0.30:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    test_priorities = prioritize_tests()

    # Select tests with a priority score of at least 3.25.
    selected_tests = [
        item["test"]
        for item in test_priorities
        if item["priority_score"] >= 3.25
    ]

    REPORTS_DIR.mkdir(exist_ok=True)

    decision = {
        "scenario": scenario_name,
        "scenario_is_synthetic": True,
        "failure_probability": round(failure_probability, 4),
        "risk_level": risk_level,
        "selected_tests": selected_tests,
        "selection_method": "weighted priority score >= 3.25",
        "total_tests": len(test_priorities),
        "selected_test_count": len(selected_tests),
        "skipped_test_count": len(test_priorities) - len(selected_tests)
    }

    output_path = REPORTS_DIR / "ml_ci_decision.json"
    output_path.write_text(
        json.dumps(decision, indent=2),
        encoding="utf-8"
    )

    print("\n[CI DECISION]")
    print("--------------------------------")
    print(f"Scenario: {scenario_name}")
    print(f"Failure probability: {failure_probability:.2%}")
    print(f"Risk level: {risk_level}")
    print(f"Selected tests: {len(selected_tests)} / {len(test_priorities)}")
    print(f"Decision report: {output_path}")

    if risk_level == "HIGH":
        print("CI BLOCKED: high build risk detected.")
        return 1

    print("CI PASSED: risk is below the HIGH threshold.")
    return 0



# --------------------------------------------------
# 5. HOT SPOT DETECTION
# --------------------------------------------------

def detect_hotspots():

    # Indicators are based on observed project results.
    # Change frequency is unavailable and is not invented.
    files = [
        {
            "file": "app.py",
            "static_analysis_issues": 1,
            "confirmed_defect_incidents": 1
        },
        {
            "file": "tests/test_app.py",
            "static_analysis_issues": 0,
            "confirmed_defect_incidents": 0
        }
    ]

    for item in files:
        item["hotspot_score"] = (
            item["static_analysis_issues"] * 0.5
            + item["confirmed_defect_incidents"] * 0.5
        )

    files.sort(
        key=lambda item: item["hotspot_score"],
        reverse=True
    )

    print("\n[4] HOT SPOT DETECTION")
    print("--------------------------------")

    for item in files:
        print(
            f"{item['file']} "
            f"| score: {item['hotspot_score']:.2f}"
        )

    print(
        "\nNote: this is a preliminary indicator-based ranking, "
        "not a code-churn or complexity analysis."
    )


# --------------------------------------------------
# 6. SAVE REAL PROJECT METRICS
# --------------------------------------------------

def save_project_metrics():

    metrics = [
        {
            "metric": "initial_tests_passed",
            "value": "10",
            "unit": "tests",
            "source": "Task 3",
            "note": "All tests passed"
        },
        {
            "metric": "test_coverage",
            "value": "88",
            "unit": "percent",
            "source": "Task 3",
            "note": "Coverage report"
        },
        {
            "metric": "repeated_test_runs",
            "value": "10",
            "unit": "runs",
            "source": "Task 3",
            "note": "All 10 runs successful"
        },
        {
            "metric": "flaky_failures",
            "value": "0",
            "unit": "failures",
            "source": "Task 3",
            "note": "No intermittent failures observed"
        },
        {
            "metric": "time_to_feedback",
            "value": "1.0473408",
            "unit": "seconds",
            "source": "Task 3",
            "note": "PowerShell Measure-Command"
        },
        {
            "metric": "tests_failed_with_injected_bug",
            "value": "2",
            "unit": "tests",
            "source": "Task 4",
            "note": "Both affected by the same SQL defect"
        },
        {
            "metric": "tests_passed_with_injected_bug",
            "value": "8",
            "unit": "tests",
            "source": "Task 4",
            "note": "Intentional defect reproduction"
        },
        {
            "metric": "tests_passed_after_fix",
            "value": "10",
            "unit": "tests",
            "source": "Task 4",
            "note": "All tests passed after correction"
        },
        {
            "metric": "commit_count",
            "value": "N/A",
            "unit": "commits",
            "source": "Not collected",
            "note": "No verified commit history available"
        },
        {
            "metric": "code_review_delay",
            "value": "N/A",
            "unit": "hours",
            "source": "Not collected",
            "note": "No verified review timestamps available"
        }
    ]

    pd.DataFrame(metrics).to_csv(
        METRICS_PATH,
        index=False
    )

    print("\n[5] REAL PROJECT METRICS SAVED")
    print(f"File: {METRICS_PATH}")


# --------------------------------------------------
# 7. MAIN
# --------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Task Manager ML decision support"
    )

    parser.add_argument(
        "--ci-scenario",
        choices=["low", "high"],
        help="Run a controlled CI risk-gate scenario"
    )

    args = parser.parse_args()

    print("=" * 50)
    print("TASK MANAGER - ML DECISION SUPPORT")
    print("=" * 50)

    dataset = generate_dataset()
    model = train_build_risk_model(dataset)

    if args.ci_scenario:
        exit_code = run_ci_analysis(model, args.ci_scenario)
        save_project_metrics()
        sys.exit(exit_code)

    prioritize_tests()
    detect_hotspots()
    save_project_metrics()

    print("\n" + "=" * 50)
    print("ML ANALYSIS COMPLETED SUCCESSFULLY")
    print("=" * 50)


if __name__ == "__main__":
    main()

