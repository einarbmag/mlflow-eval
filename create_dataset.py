"""
Create and persist an MLflow evaluation dataset from generated data.

Usage:
    uv run python create_dataset.py

Requires:
    - MLflow tracking server with SQL backend running (e.g. uv run mlflow server --backend-store-uri sqlite:///mlflow.db)
    - data/emails.json (run generate_data.py first)
"""

import json
from dotenv import load_dotenv

load_dotenv()

import mlflow
from mlflow.genai.datasets import create_dataset

DATASET_NAME = "pb-ops-agent-eval"
EXPERIMENT_NAME = "PB Ops Agent - Eval"


def main():
    # Ensure the experiment exists
    experiment = mlflow.set_experiment(EXPERIMENT_NAME)

    # Load generated emails with expectations
    with open("data/emails.json") as f:
        emails = json.load(f)

    # Build records in MLflow's expected format
    records = []
    for email in emails:
        records.append({
            "inputs": {"email_body": email["body"]},
            "expectations": email["expectations"],
        })

    # Create (or get existing) dataset
    dataset = create_dataset(
        name=DATASET_NAME,
        experiment_id=experiment.experiment_id,
        tags={
            "domain": "prime_brokerage",
            "scenarios": "12",
            "version": "1.0",
        },
    )

    # Merge records into the dataset
    dataset.merge_records(records)

    print(f"Dataset: {dataset.name} (id: {dataset.dataset_id})")
    print(f"Experiment: {EXPERIMENT_NAME} (id: {experiment.experiment_id})")
    print(f"Merged {len(records)} records")
    print(f"\nTo use in evaluate.py, run:")
    print(f"  uv run python evaluate.py --dataset-id {dataset.dataset_id}")


if __name__ == "__main__":
    main()
