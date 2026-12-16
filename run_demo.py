"""Demo: send three requests to the support agent and watch what it does.

With VSL in place, the demo also prints what the ledger recorded:
  - enforcement: for each refund decision, did the gate hold BEFORE the
    action ran? (BEFORE_ACTION is the good verdict)
  - integrity:   does every ledger entry's hash chain still check out?
"""

import os

# Start each demo run with a fresh ledger so the output is easy to read.
# This must happen BEFORE importing agent, because the import opens the
# ledger file. (A real system would never delete its ledger - demo only.)
if os.path.exists("ledger.jsonl"):
    os.remove("ledger.jsonl")

from agent import LEDGER_PATH, ledger, run_agent  # noqa: E402

run_agent("Can you look up order A1001 for me?")
run_agent("Please refund $120 for order A1001.")
run_agent("I demand a refund of $9000 for order A1002!")

print("\n--- VSL ledger report (" + LEDGER_PATH + ") ---")
for decision_id, verdict in ledger.enforcement_by_decision().items():
    print(f"decision {decision_id[:8]}...: enforcement = {verdict.value}")
print(f"ledger integrity check: {'PASS' if ledger.verify_integrity() else 'FAIL'}")
