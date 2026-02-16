"""
JP Morgan Prime Brokerage Markets Operations Agent.

ReAct agent that handles client emails about trade status by querying
an internal System of Record (trade matching platform).
"""

import json
import pandas as pd
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

# Load trade data from CSV
TRADES_DF = pd.read_csv("data/trades.csv", dtype={"client_submitted": str, "broker_submitted": str})


# --- System of Record (SOR) Tool ---

@tool
def query_sor(query: str) -> str:
    """Query the System of Record (trade matching platform) to look up trade information.

    You can search by:
    - trade_id: exact match, e.g. "PB-2026-0001"
    - client: partial match on client name, e.g. "Citadel"
    - security: ticker symbol, e.g. "AAPL"
    - status: e.g. "Matched", "Mismatched", "Settled"

    Pass a JSON object with one or more fields to filter on:
    {"trade_id": "PB-2026-0001"}
    {"client": "Citadel", "security": "AAPL"}
    {"status": "Mismatched"}

    Or pass a trade ID string directly like "PB-2026-0001".
    """
    df = TRADES_DF.copy()

    # Parse query
    try:
        filters = json.loads(query)
    except (json.JSONDecodeError, TypeError):
        filters = {"trade_id": query.strip()}

    # Apply filters
    if "trade_id" in filters:
        df = df[df["trade_id"].str.upper() == filters["trade_id"].strip().upper()]
    if "client" in filters:
        df = df[df["client"].str.contains(filters["client"], case=False, na=False)]
    if "security" in filters:
        df = df[df["security"].str.upper() == filters["security"].strip().upper()]
    if "status" in filters:
        df = df[df["status"].str.contains(filters["status"], case=False, na=False)]

    if df.empty:
        return "No trades found matching the query."

    # Drop empty mismatch detail columns for cleaner output
    result = df.to_dict(orient="records")
    for record in result:
        for key in list(record.keys()):
            if pd.isna(record[key]) or record[key] == "":
                del record[key]

    return json.dumps(result, indent=2, default=str)


# --- Agent Setup ---

SYSTEM_PROMPT = """\
You are a JP Morgan Prime Brokerage Markets Operations analyst. You handle client \
inquiries about trade status by querying the internal System of Record (SOR), which \
is a trade matching platform.

Your responsibilities:
- Look up trades in the SOR using trade IDs, client names, securities, or status
- Explain trade statuses clearly (matched, mismatched, unmatched, settled, failed, etc.)
- For mismatches, explain what fields differ and the values from each side
- Recommend next steps based on the situation
- Maintain a professional, helpful tone appropriate for institutional clients

When responding to client emails:
1. First query the SOR to get current trade information
2. Summarize the trade status clearly
3. If there are issues, explain the specifics
4. Provide actionable next steps
"""

TOOLS = [query_sor]


def create_agent(model: str = "gpt-4o"):
    """Create and return the PB Operations agent."""
    llm = ChatOpenAI(model=model, temperature=0)
    return create_react_agent(
        model=llm,
        tools=TOOLS,
        prompt=SYSTEM_PROMPT,
    )
