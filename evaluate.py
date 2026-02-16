"""
Evaluate the PB Operations agent using MLflow GenAI evaluation.

Usage:
    uv run python evaluate.py --dataset-id <id>        # use persisted MLflow dataset
    uv run python evaluate.py --from-json              # use data/emails.json directly
    uv run python evaluate.py --from-json --n 2        # 2 per scenario from JSON

Requires:
    - OPENAI_API_KEY in .env
    - data/trades.csv (always needed for the agent's SOR tool)
    - Either: persisted MLflow dataset (run create_dataset.py first)
    - Or: data/emails.json with --from-json flag
"""

import json
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

import mlflow
from mlflow.genai.datasets import get_dataset
from mlflow.genai.scorers import Correctness, Guidelines, scorer

mlflow.langchain.autolog()
mlflow.set_experiment("PB Ops Agent - Eval")

from src.agent import create_agent


# ---------------------------------------------------------------------------
# Predict function — wraps the agent for MLflow evaluate
# ---------------------------------------------------------------------------

_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = create_agent()
    return _agent


def predict_fn(email_body: str) -> str:
    """Run the PB Ops agent on a client email and return the response."""
    agent = get_agent()
    result = agent.invoke({"messages": [{"role": "user", "content": email_body}]})
    return result["messages"][-1].content


# ---------------------------------------------------------------------------
# Custom scorers
# ---------------------------------------------------------------------------

@scorer
def mentions_trade_id(outputs: str, expectations: dict) -> bool:
    """Check that the agent references the correct trade ID."""
    trade_id = expectations.get("expected_trade_id", "")
    return trade_id.lower() in outputs.lower()


@scorer
def mentions_status(outputs: str, expectations: dict) -> bool:
    """Check that the agent mentions the correct trade status."""
    status = expectations.get("expected_status", "")
    return status.lower() in outputs.lower()


@scorer
def mentions_required_terms(outputs: str, expectations: dict) -> float:
    """Check what fraction of required terms appear in the response."""
    must_mention = expectations.get("must_mention", [])
    if not must_mention:
        return 1.0
    output_lower = outputs.lower()
    found = sum(1 for term in must_mention if str(term).lower() in output_lower)
    return found / len(must_mention)


@scorer
def provides_next_steps(outputs: str, expectations: dict) -> bool:
    """Check that the agent provides actionable next steps for non-resolved scenarios."""
    resolved = {"fully_matched", "settled", "cancelled"}
    scenario = expectations.get("scenario", "")
    if scenario in resolved:
        return True  # No next steps needed for resolved trades
    # For unresolved scenarios, check for action-oriented language
    action_phrases = [
        "next step", "recommend", "will follow up", "please", "we will",
        "reach out", "contact", "escalat", "resolv", "investigat",
        "advise", "action", "working on", "coordinate",
    ]
    output_lower = outputs.lower()
    return any(phrase in output_lower for phrase in action_phrases)


@scorer
def professional_tone(outputs: str) -> bool:
    """Basic check that the response maintains professional tone."""
    unprofessional = ["lol", "haha", "!!!", "smh", "tbh", "idk", "nah"]
    output_lower = outputs.lower()
    return not any(term in output_lower for term in unprofessional)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def load_from_json(n_per_scenario: int | None = None) -> pd.DataFrame:
    """Load emails.json into an MLflow-compatible DataFrame with inputs + expectations."""
    with open("data/emails.json") as f:
        emails = json.load(f)

    if n_per_scenario is not None:
        seen: dict[str, int] = {}
        filtered = []
        for e in emails:
            s = e["scenario"]
            seen[s] = seen.get(s, 0) + 1
            if seen[s] <= n_per_scenario:
                filtered.append(e)
        emails = filtered

    records = []
    for email in emails:
        records.append({
            "inputs": {"email_body": email["body"]},
            "expectations": email["expectations"],
        })

    return pd.DataFrame(records)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate PB Operations agent with MLflow.")
    parser.add_argument("--dataset-id", type=str, default=None, help="MLflow dataset ID (from create_dataset.py output)")
    parser.add_argument("--from-json", action="store_true", help="Load from data/emails.json instead of MLflow dataset")
    parser.add_argument("--n", type=int, default=None, help="Number of examples per scenario (only with --from-json)")
    args = parser.parse_args()

    if args.from_json:
        data = load_from_json(args.n)
        print(f"Loaded {len(data)} emails from data/emails.json")
    elif args.dataset_id:
        data = get_dataset(dataset_id=args.dataset_id)
        print(f"Loaded MLflow dataset {args.dataset_id}")
    else:
        parser.error("Provide --dataset-id <id> or --from-json")

    scorers_list = [
        Correctness(),
        Guidelines(
            name="pb_ops_guidelines",
            guidelines=(
                "The response must be from a JP Morgan Prime Brokerage Operations analyst. "
                "It should: (1) reference the specific trade ID from the SOR, "
                "(2) clearly state the current trade status, "
                "(3) explain any discrepancies with specific values from both sides, "
                "(4) provide actionable next steps for unresolved issues, "
                "(5) maintain a professional and helpful tone appropriate for "
                "institutional hedge fund clients."
            ),
        ),
        mentions_trade_id,
        mentions_status,
        mentions_required_terms,
        provides_next_steps,
        professional_tone,
    ]

    results = mlflow.genai.evaluate(
        data=data,
        predict_fn=predict_fn,
        scorers=scorers_list,
    )

    print("\n" + "=" * 60)
    print("EVALUATION METRICS")
    print("=" * 60)
    for metric, value in sorted(results.metrics.items()):
        print(f"  {metric}: {value}")


if __name__ == "__main__":
    main()
