# PB Ops Agent — MLflow Eval

A ReAct agent simulating a JP Morgan Prime Brokerage Markets Operations desk, evaluated with MLflow GenAI.

The agent handles client (hedge fund) emails asking about trade status by querying an internal System of Record (SOR) — a trade matching platform that receives trade details from both the client and the executing broker.

## Setup

```bash
# Install dependencies
uv sync

# Set your OpenAI API key
cp .env.example .env
# Edit .env with your key
```

## Scenarios

The system simulates 12 trade matching scenarios (see [scenarios.md](scenarios.md)):

| Category | Scenario | Description |
|----------|----------|-------------|
| Matched | `fully_matched` | Both sides agree, trade confirmed |
| Matched | `settled` | Trade matched and settled |
| Mismatched | `price_mismatch` | Execution price differs between client and broker |
| Mismatched | `quantity_mismatch` | Share count differs |
| Mismatched | `settlement_date_mismatch` | Expected settlement date differs |
| Mismatched | `commission_mismatch` | Commission/fee amount differs |
| Unmatched | `awaiting_broker` | Client submitted, broker side pending |
| Unmatched | `alleged_trade` | Broker submitted, client hasn't affirmed |
| Other | `cancelled` | Trade cancelled post-execution |
| Other | `failed_settlement` | Settlement failed (e.g. insufficient shares) |
| Other | `pending_amendment` | Amendment submitted, awaiting acceptance |
| Other | `dkd` | Broker denied knowledge of the trade |

## Usage

### 1. Generate synthetic data

```bash
uv run python generate_data.py --n 3  # 3 examples per scenario = 36 total
```

Outputs:
- `data/trades.csv` — trade records (loaded by the agent's SOR tool via pandas)
- `data/emails.json` — client emails with expectations for evaluation

### 2. Run the agent

```bash
uv run python main.py          # process all emails
uv run python main.py 1 7 24   # process specific emails (1-based index)
```

### 3. Evaluate with MLflow

**Option A: From JSON directly**
```bash
uv run python evaluate.py --from-json          # all emails
uv run python evaluate.py --from-json --n 1    # 1 per scenario (12 total)
```

**Option B: Using a persisted MLflow dataset**
```bash
uv run python create_dataset.py
# Outputs a dataset ID, then:
uv run python evaluate.py --dataset-id <id>
```

### 4. View traces in MLflow UI

```bash
uv run mlflow ui
# Open http://localhost:5000
```

Traces are logged automatically via `mlflow.langchain.autolog()` under the "PB Ops Agent" and "PB Ops Agent - Eval" experiments.

## Evaluation Scorers

| Scorer | Type | Description |
|--------|------|-------------|
| `Correctness` | LLM judge | Overall factual correctness vs expectations |
| `pb_ops_guidelines` | LLM judge | Professional tone, trade ID, status, next steps |
| `mentions_trade_id` | Custom (bool) | Response contains the correct trade ID |
| `mentions_status` | Custom (bool) | Response contains the correct SOR status |
| `mentions_required_terms` | Custom (float) | Fraction of key terms present in response |
| `provides_next_steps` | Custom (bool) | Actionable next steps for unresolved scenarios |
| `professional_tone` | Custom (bool) | No unprofessional language |

## Project Structure

```
generate_data.py      — synthetic data generation script
create_dataset.py     — persist eval data to MLflow dataset
evaluate.py           — run MLflow GenAI evaluation
main.py               — run agent against emails interactively
scenarios.md          — scenario definitions
src/
  agent.py            — ReAct agent + SOR query tool
data/
  trades.csv          — generated trade records
  emails.json         — generated client emails with expectations
```
