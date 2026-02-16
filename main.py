"""
Run the PB Operations agent against synthetic client emails.

Usage:
    uv run python main.py              # run all emails
    uv run python main.py 1 5 12       # run specific emails (1-based index)
"""

import json
import sys
import mlflow
from dotenv import load_dotenv

load_dotenv()

mlflow.langchain.autolog()
mlflow.set_experiment("PB Ops Agent")

from src.agent import create_agent


def load_emails() -> list[dict]:
    with open("data/emails.json") as f:
        return json.load(f)


def main():
    emails = load_emails()
    agent = create_agent()

    if len(sys.argv) > 1:
        indices = [int(i) - 1 for i in sys.argv[1:]]
    else:
        indices = range(len(emails))

    for i in indices:
        email = emails[i]
        print(f"\n{'='*80}")
        print(f"EMAIL {email['id']} | Scenario: {email['scenario']} | From: {email['from']}")
        print(f"Subject: {email['subject']}")
        print(f"Trade: {email['trade_id']}")
        print(f"{'='*80}")
        print(email["body"])
        print(f"\n{'-'*80}")
        print("AGENT RESPONSE:")
        print(f"{'-'*80}\n")

        result = agent.invoke({"messages": [{"role": "user", "content": email["body"]}]})
        print(f"\n{result['messages'][-1].content}")
        print()


if __name__ == "__main__":
    main()
