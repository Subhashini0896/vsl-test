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

## VSL protection

The refund tool is guarded with [VSL-Core](https://github.com/supersemantics/VSL-Core)
(`super-semantics-vsl`):

- An **Invariant** gate sits in front of `issue_refund`: refunds over $500
  are blocked and escalated for human review (a Terminal State). The agent
  cannot bypass it — the gate runs before the tool, every time.
- Every gate decision and every executed action is recorded in a
  **VerbaLedger** saved to `ledger.jsonl`. Entries are hash-chained, so the
  file is tamper-evident: editing any past entry makes
  `verify_integrity()` fail.
- The ledger's `enforcement()` check reads the records back and confirms
  the gate held **before** the action ran (`BEFORE_ACTION`).

## Run it

```powershell
python -m venv .venv                      # one-time
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python run_demo.py          # the 3-request demo
.venv\Scripts\python test_tamper.py       # proves tampering is detected
```

The demo sends three requests: an order lookup, a $120 refund (allowed),
and a $9000 refund (blocked by the invariant). It then prints the ledger's
enforcement verdicts and integrity check.

The tamper test writes a small ledger, edits one entry directly on disk
(changing a $120 refund to $9000), and shows the integrity check fail.
