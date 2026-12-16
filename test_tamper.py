"""Tamper test: prove the ledger notices when someone edits history.

Every ledger entry carries a hash of its own contents, and each entry also
stores the hash of the entry before it (a hash chain). If anyone edits a
past entry on disk - say, changing a $9000 refund record to look like $90 -
the stored hashes no longer match the edited contents, and
verify_integrity() returns False.

Run:  python test_tamper.py
"""

import json
import os

from vsl_core import JsonlLedgerStore, VerbaLedger

TEST_LEDGER = "tamper_test_ledger.jsonl"

# --- Step 1: build a small, honest ledger ---------------------------------
if os.path.exists(TEST_LEDGER):
    os.remove(TEST_LEDGER)

ledger = VerbaLedger(JsonlLedgerStore(TEST_LEDGER))
gate_entry = ledger.write_gate_decision(
    identity_key="support-agent-1",
    primitive_name="refund_at_most_500",
    allowed=True,
    decision_id="demo-decision-1",
    extra_payload={"order_id": "A1001", "amount": 120.0},
)
ledger.write_action(
    identity_key="support-agent-1",
    action_name="issue_refund",
    decision_id="demo-decision-1",
    caused_by=gate_entry.entry_id,
)

before = ledger.verify_integrity()
print(f"integrity before tampering: {'PASS' if before else 'FAIL'}")
assert before, "a freshly written ledger should verify clean"

# --- Step 2: tamper - edit one entry directly in the file -----------------
# Pretend a dishonest operator rewrites the $120 refund record to $9000,
# bypassing the ledger API and editing the raw file on disk.
with open(TEST_LEDGER, encoding="utf-8") as f:
    lines = f.read().splitlines()

entry = json.loads(lines[0])
print(f"tampering with entry 0: amount {entry['payload']['amount']} -> 9000.0")
entry["payload"]["amount"] = 9000.0
lines[0] = json.dumps(entry, sort_keys=True)

with open(TEST_LEDGER, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

# --- Step 3: a fresh reader checks the chain and catches it ---------------
tampered = VerbaLedger(JsonlLedgerStore(TEST_LEDGER))
after = tampered.verify_integrity()
print(f"integrity after tampering:  {'PASS' if after else 'FAIL'}")
assert not after, "the edited ledger must fail its integrity check"

print("\nOK: the tampered entry no longer matches its stored hash - caught.")
