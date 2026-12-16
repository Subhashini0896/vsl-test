# vsl-test

A very simple customer-support agent, built to learn how AI agents work and
how to protect them with guardrails.

## What it is

The agent has two tools:

- `get_order(order_id)` — looks up an order in a tiny fake database
- `issue_refund(order_id, amount)` — issues a refund (pretend money!)

Instead of a real AI model, a small scripted function reads the user's
request and decides which tool to call. The structure is the same as a real
agent — model decides, tools act — but no API key is needed.

## Run it

```powershell
python -m venv .venv          # one-time: create a virtual environment
.venv\Scripts\python run_demo.py
```

The demo sends three requests: an order lookup, a $120 refund, and a
$9000 refund.

## Why this matters

Right now the agent will happily refund **any** amount — there is nothing
stopping the $9000 refund. The next stage adds a VSL guardrail (an
*Invariant*) that blocks refunds over $500, plus a tamper-evident ledger
that records every decision.
