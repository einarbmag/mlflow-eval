"""
Generate synthetic prime brokerage trade data and client emails.

Usage:
    uv run python generate_data.py [--n N]

Outputs:
    data/trades.csv   — synthetic trade records
    data/emails.json  — synthetic client emails with scenario labels
"""

import argparse
import csv
import json
import os
import random
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SCENARIOS = [
    "fully_matched",
    "settled",
    "price_mismatch",
    "quantity_mismatch",
    "settlement_date_mismatch",
    "commission_mismatch",
    "awaiting_broker",
    "alleged_trade",
    "cancelled",
    "failed_settlement",
    "pending_amendment",
    "dkd",
]

CLIENTS = [
    "Millennium Partners",
    "Citadel Securities",
    "Point72 Asset Management",
    "Bridgewater Associates",
    "Two Sigma Investments",
    "DE Shaw & Co",
    "Renaissance Technologies",
    "AQR Capital Management",
]

BROKERS = [
    "Goldman Sachs",
    "Morgan Stanley",
    "Barclays",
    "UBS",
    "Deutsche Bank",
    "Jefferies",
    "Credit Suisse",
    "Nomura",
    "BofA Securities",
    "Citi",
]

SECURITIES = [
    ("AAPL", "US0378331005", 185.0, 200.0),
    ("MSFT", "US5949181045", 400.0, 420.0),
    ("TSLA", "US88160R1014", 230.0, 260.0),
    ("AMZN", "US0231351067", 195.0, 215.0),
    ("NVDA", "US67066G1040", 870.0, 910.0),
    ("GOOGL", "US02079K3059", 170.0, 185.0),
    ("META", "US30303M1027", 570.0, 600.0),
    ("JNJ", "US4781601046", 150.0, 165.0),
    ("V", "US92826C8394", 285.0, 305.0),
    ("XOM", "US30231G1022", 105.0, 120.0),
    ("BA", "US0970231058", 170.0, 185.0),
    ("BABA", "US01609W1027", 88.0, 100.0),
    ("JPM", "US46625H1005", 195.0, 215.0),
    ("HD", "US4370761029", 370.0, 395.0),
    ("DIS", "US2546871060", 105.0, 120.0),
]

SENDER_NAMES = [
    "Sarah Chen", "Mike Rodriguez", "James Park", "David Kim", "Lisa Wang",
    "Rachel Huang", "Tom Bradley", "Kevin O'Brien", "Priya Patel", "Alex Novak",
    "Chris Murphy", "Amy Liu", "Daniel Foster", "Natasha Volkov", "Sam Goldstein",
]

# Seed for reproducibility
random.seed(42)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_trade_counter = 0


def _next_trade_id() -> str:
    global _trade_counter
    _trade_counter += 1
    return f"PB-2026-{_trade_counter:04d}"


def _random_date_pair() -> tuple[date, date]:
    """Return a (trade_date, settlement_date) pair within Feb 2026."""
    td = date(2026, 2, random.randint(2, 12))
    sd = td + timedelta(days=1)
    return td, sd


def _random_price(low: float, high: float) -> float:
    return round(random.uniform(low, high), 2)


def _random_quantity() -> int:
    return random.choice([1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 10000, 12000, 15000, 20000])


def _random_commission(quantity: int) -> float:
    """Commission at ~2.5 cents per share."""
    return round(quantity * 0.025, 2)


def _pick_sender(client: str) -> tuple[str, str]:
    """Return (name, email) for a client ops person."""
    name = random.choice(SENDER_NAMES)
    domain = client.split()[0].lower()
    return name, f"ops@{domain}.com"


# ---------------------------------------------------------------------------
# Trade generation per scenario
# ---------------------------------------------------------------------------


def _base_trade() -> dict:
    ticker, isin, plow, phigh = random.choice(SECURITIES)
    side = random.choice(["BUY", "SELL"])
    qty = _random_quantity()
    price = _random_price(plow, phigh)
    td, sd = _random_date_pair()
    return {
        "trade_id": _next_trade_id(),
        "client": random.choice(CLIENTS),
        "executing_broker": random.choice(BROKERS),
        "security": ticker,
        "isin": isin,
        "side": side,
        "quantity": qty,
        "price": price,
        "trade_date": td.isoformat(),
        "settlement_date": sd.isoformat(),
        "currency": "USD",
        "commission": _random_commission(qty),
        "status": "",
        "client_submitted": True,
        "broker_submitted": True,
        "mismatch_fields": "",
        "client_price": "",
        "broker_price": "",
        "client_quantity": "",
        "broker_quantity": "",
        "client_settlement_date": "",
        "broker_settlement_date": "",
        "client_commission": "",
        "broker_commission": "",
        "notes": "",
    }


def gen_fully_matched() -> dict:
    t = _base_trade()
    t["status"] = "Matched"
    t["notes"] = "Both sides agree on all fields. Trade confirmed."
    return t


def gen_settled() -> dict:
    t = _base_trade()
    t["status"] = "Settled"
    t["notes"] = f"Trade matched and settled successfully on {t['settlement_date']}."
    return t


def gen_price_mismatch() -> dict:
    t = _base_trade()
    t["status"] = "Mismatched"
    client_price = t["price"]
    offset = round(random.uniform(0.30, 1.50), 2)
    broker_price = round(client_price + random.choice([-1, 1]) * offset, 2)
    t["mismatch_fields"] = "price"
    t["client_price"] = str(client_price)
    t["broker_price"] = str(broker_price)
    t["notes"] = f"Price break: client ${client_price} vs broker ${broker_price}. Awaiting resolution."
    return t


def gen_quantity_mismatch() -> dict:
    t = _base_trade()
    t["status"] = "Mismatched"
    client_qty = t["quantity"]
    broker_qty = client_qty + random.choice([-1, 1]) * random.choice([500, 1000, 1500, 2000])
    broker_qty = max(100, broker_qty)
    t["mismatch_fields"] = "quantity"
    t["client_quantity"] = str(client_qty)
    t["broker_quantity"] = str(broker_qty)
    t["notes"] = f"Quantity break: client {client_qty} vs broker {broker_qty} shares."
    return t


def gen_settlement_date_mismatch() -> dict:
    t = _base_trade()
    t["status"] = "Mismatched"
    client_sd = t["settlement_date"]
    broker_sd = (date.fromisoformat(client_sd) + timedelta(days=1)).isoformat()
    t["mismatch_fields"] = "settlement_date"
    t["client_settlement_date"] = client_sd
    t["broker_settlement_date"] = broker_sd
    t["notes"] = f"Settlement date break: client {client_sd} vs broker {broker_sd}."
    return t


def gen_commission_mismatch() -> dict:
    t = _base_trade()
    t["status"] = "Mismatched"
    client_comm = t["commission"]
    broker_comm = round(client_comm * random.uniform(1.3, 1.8), 2)
    t["mismatch_fields"] = "commission"
    t["client_commission"] = str(client_comm)
    t["broker_commission"] = str(broker_comm)
    t["notes"] = f"Commission break: client ${client_comm} vs broker ${broker_comm}."
    return t


def gen_awaiting_broker() -> dict:
    t = _base_trade()
    t["status"] = "Unmatched - Awaiting Broker"
    t["broker_submitted"] = False
    t["notes"] = f"Client allocation received. {t['executing_broker']} has not yet submitted their side."
    return t


def gen_alleged_trade() -> dict:
    t = _base_trade()
    t["status"] = "Unmatched - Alleged"
    t["client_submitted"] = False
    t["notes"] = f"{t['executing_broker']} submitted trade details. {t['client']} has not yet affirmed."
    return t


def gen_cancelled() -> dict:
    t = _base_trade()
    t["status"] = "Cancelled"
    t["notes"] = f"Trade cancelled by mutual agreement on {t['trade_date']}. Reason: erroneous execution."
    return t


def gen_failed_settlement() -> dict:
    t = _base_trade()
    t["status"] = "Failed Settlement"
    shortfall = random.randint(500, max(500, t["quantity"] // 2))
    available = t["quantity"] - shortfall
    t["notes"] = (
        f"Settlement failed on {t['settlement_date']}. "
        f"Insufficient shares in client custody account "
        f"(only {available} {t['security']} available, short {shortfall} shares)."
    )
    return t


def gen_pending_amendment() -> dict:
    t = _base_trade()
    t["status"] = "Pending Amendment"
    original_qty = t["quantity"]
    new_qty = original_qty - random.choice([1000, 2000, 3000])
    new_qty = max(500, new_qty)
    t["notes"] = (
        f"Originally matched at {original_qty} shares. "
        f"{t['client']} submitted amendment to reduce to {new_qty} shares. "
        f"Awaiting {t['executing_broker']} acceptance."
    )
    return t


def gen_dkd() -> dict:
    t = _base_trade()
    t["status"] = "DK'd"
    t["broker_submitted"] = False
    ticket = f"{t['executing_broker'].split()[0].upper()[:3]}-EX-{random.randint(10000, 99999)}"
    t["notes"] = (
        f"{t['executing_broker']} DK'd the trade — claims no knowledge of this execution. "
        f"{t['client']} references ticket {ticket}."
    )
    return t


GENERATORS = {
    "fully_matched": gen_fully_matched,
    "settled": gen_settled,
    "price_mismatch": gen_price_mismatch,
    "quantity_mismatch": gen_quantity_mismatch,
    "settlement_date_mismatch": gen_settlement_date_mismatch,
    "commission_mismatch": gen_commission_mismatch,
    "awaiting_broker": gen_awaiting_broker,
    "alleged_trade": gen_alleged_trade,
    "cancelled": gen_cancelled,
    "failed_settlement": gen_failed_settlement,
    "pending_amendment": gen_pending_amendment,
    "dkd": gen_dkd,
}

# ---------------------------------------------------------------------------
# Email generation per scenario
# ---------------------------------------------------------------------------

EMAIL_TEMPLATES: dict[str, list[str]] = {
    "fully_matched": [
        (
            "Hi JPM Ops,\n\n"
            "Can you confirm that our {side} {quantity} {security} trade (ref {trade_id}) "
            "has been matched and is on track for settlement on {settlement_date}? "
            "We show {quantity} shares at ${price} via {executing_broker}.\n\n"
            "Thanks,\n{sender_name}\n{client} — Operations"
        ),
        (
            "Hello,\n\n"
            "Checking in on trade {trade_id} — {side} {quantity} {security} at ${price} "
            "executed through {executing_broker} on {trade_date}. "
            "Is this fully matched on your end?\n\n"
            "Best,\n{sender_name}\n{client}"
        ),
    ],
    "settled": [
        (
            "Hi,\n\n"
            "We'd like to confirm that our {security} {side} trade from {trade_date} has settled. "
            "Trade ref {trade_id}, {quantity} shares at ${price} through {executing_broker}. "
            "Can you verify the settlement status?\n\n"
            "Best,\n{sender_name}\n{client} — Settlements"
        ),
        (
            "Hi JPM,\n\n"
            "Quick check — has trade {trade_id} ({side} {quantity} {security} via "
            "{executing_broker}) settled as expected on {settlement_date}? "
            "We need confirmation for our books.\n\n"
            "Thanks,\n{sender_name}\n{client}"
        ),
    ],
    "price_mismatch": [
        (
            "Hi JPM Team,\n\n"
            "We're seeing a price discrepancy on our {security} {side} from {trade_date}. "
            "Our records show an execution price of ${price} for {quantity} shares via "
            "{executing_broker} (ref {trade_id}), but the broker confirm shows a different price.\n\n"
            "Can you check the matching platform and let us know what's showing? "
            "We need this resolved before settlement.\n\n"
            "Regards,\n{sender_name}\n{client} — Trade Operations"
        ),
        (
            "URGENT: Price break on {security} trade {trade_id}\n\n"
            "Hi,\n\n"
            "There is a price break on trade {trade_id}. We have ${price} for {quantity} shares "
            "({side}) via {executing_broker}. The SOR should show the discrepancy. "
            "Please advise on next steps.\n\n"
            "{sender_name}\n{client}"
        ),
    ],
    "quantity_mismatch": [
        (
            "Hello,\n\n"
            "We submitted an allocation for {quantity} {security} shares ({side}) via "
            "{executing_broker} on {trade_date}, trade ref {trade_id}. However, we're hearing "
            "the execution was for a different quantity. Can you check what's showing in the SOR?\n\n"
            "Thanks,\n{sender_name}\n{client}"
        ),
        (
            "Hi,\n\n"
            "There seems to be a quantity discrepancy on {trade_id} — {side} {security} "
            "through {executing_broker}. We allocated {quantity} shares but the numbers "
            "don't match. What does your system show?\n\n"
            "{sender_name}\n{client} — Operations"
        ),
    ],
    "settlement_date_mismatch": [
        (
            "Hi Ops,\n\n"
            "For our {security} {side} trade {trade_id} ({quantity} shares at ${price}), "
            "we have this settling on {settlement_date}. Our custodian is showing a different "
            "settlement date. Can you confirm what JP Morgan's books show and whether the "
            "executing broker ({executing_broker}) has the same date?\n\n"
            "{sender_name}\n{client} — Settlements"
        ),
        (
            "Hi JPM,\n\n"
            "Settlement date question on {trade_id}: we expect {settlement_date} but there "
            "may be a mismatch with {executing_broker}. Can you look into this?\n\n"
            "Thanks,\n{sender_name}\n{client}"
        ),
    ],
    "commission_mismatch": [
        (
            "Hi JPM,\n\n"
            "We're reviewing commissions on our {security} {side} from {trade_date} "
            "(ref {trade_id}, {quantity} shares at ${price} via {executing_broker}). "
            "Our rate sheet shows a different commission than what's on the confirm. "
            "Can you look into what rate was applied?\n\n"
            "Thanks,\n{sender_name}\n{client} — Operations"
        ),
        (
            "Hello,\n\n"
            "Commission discrepancy on trade {trade_id} ({side} {quantity} {security} "
            "via {executing_broker}). We believe the commission is incorrect. "
            "Please check the SOR.\n\n"
            "{sender_name}\n{client}"
        ),
    ],
    "awaiting_broker": [
        (
            "Hi,\n\n"
            "We submitted our allocation for {quantity} {security} shares ({side} at ${price}) "
            "through {executing_broker} — trade ref {trade_id}. It's still showing as unmatched. "
            "Has {executing_broker} submitted their side yet? Settlement is {settlement_date}.\n\n"
            "Can you follow up with them?\n\n"
            "Thanks,\n{sender_name}\n{client}"
        ),
        (
            "Hi JPM Team,\n\n"
            "Trade {trade_id} is still unmatched. We sent our {side} allocation for "
            "{quantity} {security} via {executing_broker} on {trade_date}. "
            "What's the holdup on the broker side?\n\n"
            "{sender_name}\n{client} — Operations"
        ),
    ],
    "alleged_trade": [
        (
            "Hi JPM Team,\n\n"
            "We received a notification about an alleged trade {trade_id} — a {side} of "
            "{quantity} {security} shares at ${price} via {executing_broker}. "
            "We don't have this in our blotter. Can you tell us more about when it was "
            "submitted and by whom?\n\n"
            "Thanks,\n{sender_name}\n{client}"
        ),
        (
            "Hello,\n\n"
            "We see an alleged trade {trade_id} ({side} {quantity} {security} via "
            "{executing_broker}) that we haven't affirmed. Can you provide details? "
            "We need to check with our desk.\n\n"
            "{sender_name}\n{client} — Operations"
        ),
    ],
    "cancelled": [
        (
            "Hi,\n\n"
            "Following up on the {security} trade from {trade_date} (ref {trade_id}, "
            "{side} {quantity} at ${price} via {executing_broker}). We agreed to cancel this. "
            "Can you confirm the cancellation has been processed and there's no pending "
            "settlement obligation?\n\n"
            "Regards,\n{sender_name}\n{client} — Trade Operations"
        ),
        (
            "Hi JPM,\n\n"
            "Can you confirm that trade {trade_id} ({side} {quantity} {security} via "
            "{executing_broker}) has been fully cancelled? We want to make sure "
            "nothing settles on this.\n\n"
            "{sender_name}\n{client}"
        ),
    ],
    "failed_settlement": [
        (
            "URGENT: Settlement failure on {trade_id}\n\n"
            "Hi Ops Team,\n\n"
            "We were expecting settlement of our {security} {side} ({trade_id}, {quantity} shares "
            "at ${price} via {executing_broker}) on {settlement_date}, but it failed. "
            "Can you explain what happened and what are the next steps?\n\n"
            "This is a priority.\n\n"
            "{sender_name}\n{client}"
        ),
        (
            "Hi,\n\n"
            "Trade {trade_id} failed to settle on {settlement_date}. {side} {quantity} "
            "{security} through {executing_broker}. What went wrong and how do we resolve this?\n\n"
            "{sender_name}\n{client} — Settlements"
        ),
    ],
    "pending_amendment": [
        (
            "Hi,\n\n"
            "We submitted an amendment on our {security} {side} trade (ref {trade_id}) to adjust "
            "the quantity. Has {executing_broker} accepted the amendment yet? "
            "We need to know before EOD.\n\n"
            "Thanks,\n{sender_name}\n{client} — Operations"
        ),
        (
            "Hello,\n\n"
            "Checking on the amendment status for {trade_id} ({side} {security} via "
            "{executing_broker}). We requested a change and are waiting on acceptance. "
            "Any update?\n\n"
            "{sender_name}\n{client}"
        ),
    ],
    "dkd": [
        (
            "ESCALATION: {executing_broker} DK on {security} trade {trade_id}\n\n"
            "Hi JPM,\n\n"
            "We have a serious issue. We submitted an allocation for {quantity} {security} shares "
            "({side} at ${price}) executed through {executing_broker} (ref {trade_id}), and "
            "{executing_broker} is claiming they don't know this trade.\n\n"
            "Can you help escalate this with {executing_broker}'s operations team? "
            "This needs to be resolved today.\n\n"
            "Urgently,\n{sender_name}\n{client} — Operations"
        ),
        (
            "Hi,\n\n"
            "{executing_broker} has DK'd trade {trade_id} ({side} {quantity} {security}). "
            "We have execution evidence. Please investigate and help resolve.\n\n"
            "{sender_name}\n{client}"
        ),
    ],
}

def _build_expectations(trade: dict, scenario: str) -> dict:
    """Build ground-truth expectations for evaluating agent responses."""
    base = {
        "expected_trade_id": trade["trade_id"],
        "expected_status": trade["status"],
        "scenario": scenario,
    }

    if scenario == "fully_matched":
        base["must_mention"] = ["matched", trade["trade_id"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} is fully matched. "
            f"{trade['side']} {trade['quantity']} {trade['security']} at ${trade['price']} "
            f"via {trade['executing_broker']}. On track for settlement {trade['settlement_date']}."
        )
    elif scenario == "settled":
        base["must_mention"] = ["settled", trade["trade_id"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has been matched and settled successfully "
            f"on {trade['settlement_date']}."
        )
    elif scenario == "price_mismatch":
        base["must_mention"] = ["price", "mismatch", trade["client_price"], trade["broker_price"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has a price mismatch. "
            f"Client: ${trade['client_price']}, Broker: ${trade['broker_price']}."
        )
    elif scenario == "quantity_mismatch":
        base["must_mention"] = ["quantity", "mismatch", trade["client_quantity"], trade["broker_quantity"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has a quantity mismatch. "
            f"Client: {trade['client_quantity']}, Broker: {trade['broker_quantity']}."
        )
    elif scenario == "settlement_date_mismatch":
        base["must_mention"] = ["settlement", "mismatch", trade["client_settlement_date"], trade["broker_settlement_date"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has a settlement date mismatch. "
            f"Client: {trade['client_settlement_date']}, Broker: {trade['broker_settlement_date']}."
        )
    elif scenario == "commission_mismatch":
        base["must_mention"] = ["commission", "mismatch", trade["client_commission"], trade["broker_commission"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has a commission mismatch. "
            f"Client: ${trade['client_commission']}, Broker: ${trade['broker_commission']}."
        )
    elif scenario == "awaiting_broker":
        base["must_mention"] = ["unmatched", trade["executing_broker"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} is unmatched. Client submitted but "
            f"{trade['executing_broker']} has not yet submitted their side."
        )
    elif scenario == "alleged_trade":
        base["must_mention"] = ["alleged", trade["executing_broker"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} is alleged. {trade['executing_broker']} submitted "
            f"but {trade['client']} has not yet affirmed."
        )
    elif scenario == "cancelled":
        base["must_mention"] = ["cancelled", trade["trade_id"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has been cancelled. No settlement obligation."
        )
    elif scenario == "failed_settlement":
        base["must_mention"] = ["failed", "settlement", trade["trade_id"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} failed settlement. {trade['notes']}"
        )
    elif scenario == "pending_amendment":
        base["must_mention"] = ["amendment", "pending", trade["executing_broker"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} has a pending amendment. {trade['notes']}"
        )
    elif scenario == "dkd":
        base["must_mention"] = ["dk", trade["executing_broker"]]
        base["expected_summary"] = (
            f"Trade {trade['trade_id']} was DK'd by {trade['executing_broker']}. "
            f"Client needs to provide execution evidence."
        )

    return base


_email_counter = 0


def generate_email(trade: dict, scenario: str) -> dict:
    global _email_counter
    _email_counter += 1

    templates = EMAIL_TEMPLATES[scenario]
    template = random.choice(templates)

    sender_name, sender_email = _pick_sender(trade["client"])

    subject_map = {
        "fully_matched": f"Confirm match status — {trade['trade_id']} {trade['security']}",
        "settled": f"Settlement confirmation — {trade['security']} {trade['side'].lower()} {trade['trade_date']}",
        "price_mismatch": f"Price break on {trade['security']} trade {trade['trade_id']}",
        "quantity_mismatch": f"{trade['security']} quantity discrepancy — {trade['trade_id']}",
        "settlement_date_mismatch": f"{trade['security']} settlement date question — {trade['trade_id']}",
        "commission_mismatch": f"Commission discrepancy on {trade['security']} trade",
        "awaiting_broker": f"{trade['security']} trade still unmatched — {trade['trade_id']}",
        "alleged_trade": f"Alleged {trade['security']} trade — {trade['trade_id']}",
        "cancelled": f"Confirm cancellation — {trade['security']} trade {trade['trade_id']}",
        "failed_settlement": f"URGENT: {trade['security']} settlement failure — {trade['trade_id']}",
        "pending_amendment": f"Amendment status — {trade['security']} trade {trade['trade_id']}",
        "dkd": f"{trade['executing_broker']} DK on {trade['security']} — {trade['trade_id']} — ESCALATION",
    }

    body = template.format(sender_name=sender_name, **trade)
    expectations = _build_expectations(trade, scenario)

    return {
        "id": f"EMAIL-{_email_counter:04d}",
        "scenario": scenario,
        "trade_id": trade["trade_id"],
        "from": sender_email,
        "subject": subject_map[scenario],
        "body": body,
        "expectations": expectations,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

TRADE_CSV_COLUMNS = [
    "trade_id", "client", "executing_broker", "security", "isin", "side",
    "quantity", "price", "trade_date", "settlement_date", "currency", "commission",
    "status", "client_submitted", "broker_submitted", "mismatch_fields",
    "client_price", "broker_price", "client_quantity", "broker_quantity",
    "client_settlement_date", "broker_settlement_date",
    "client_commission", "broker_commission", "notes",
]


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic PB trade data and emails.")
    parser.add_argument("--n", type=int, default=3, help="Number of examples per scenario (default: 3)")
    args = parser.parse_args()

    os.makedirs("data", exist_ok=True)

    all_trades = []
    all_emails = []

    for scenario in SCENARIOS:
        gen_fn = GENERATORS[scenario]
        for _ in range(args.n):
            trade = gen_fn()
            all_trades.append(trade)
            email = generate_email(trade, scenario)
            all_emails.append(email)

    # Write trades CSV
    with open("data/trades.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TRADE_CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(all_trades)

    # Write emails JSON
    with open("data/emails.json", "w") as f:
        json.dump(all_emails, f, indent=2)

    print(f"Generated {len(all_trades)} trades -> data/trades.csv")
    print(f"Generated {len(all_emails)} emails -> data/emails.json")
    print(f"({args.n} per scenario x {len(SCENARIOS)} scenarios)")


if __name__ == "__main__":
    main()
