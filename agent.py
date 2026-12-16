"""A very simple customer-support agent, now protected with VSL.

Structure:
  1. TOOLS     - functions the agent can call (get_order, issue_refund)
  2. MODEL     - scripted stand-in for an AI model (no API key needed)
  3. VSL GUARD - an Invariant gate in front of issue_refund:
                 refunds over $500 are blocked, and every decision is
                 recorded in a tamper-evident ledger (ledger.jsonl)
  4. AGENT     - glue: model decides, guard checks, tool acts
"""

import asyncio
import re
import uuid

from vsl_core import (
    Invariant,
    InvariantViolation,
    JsonlLedgerStore,
    LedgerEntryType,
    TerminalState,
    VerbaLedger,
)
from vsl_core.conformance.reference_adapter import PlainPythonReferenceAdapter

# ---------------------------------------------------------------------------
# A tiny fake database of orders, so the tools have something to work with.
# ---------------------------------------------------------------------------
ORDERS = {
    "A1001": {"item": "Wireless headphones", "price": 120.00, "status": "delivered"},
    "A1002": {"item": "Standing desk", "price": 9000.00, "status": "delivered"},
}


# ---------------------------------------------------------------------------
# 1. TOOLS - plain Python functions the agent is allowed to use.
# ---------------------------------------------------------------------------
def get_order(order_id):
    """Look up an order in the database."""
    order = ORDERS.get(order_id)
    if order is None:
        return f"No order found with id {order_id}."
    return (
        f"Order {order_id}: {order['item']}, "
        f"${order['price']:.2f}, status: {order['status']}"
    )


def issue_refund(order_id, amount):
    """Refund money to the customer. (In real life this would move money!)"""
    if order_id not in ORDERS:
        return f"Cannot refund: no order found with id {order_id}."
    return f"REFUND ISSUED: ${amount:.2f} refunded for order {order_id}."


# ---------------------------------------------------------------------------
# 2. MODEL - a scripted stand-in for an AI model.
# ---------------------------------------------------------------------------
def scripted_model(user_message):
    text = user_message.lower()

    order_match = re.search(r"\b([a-z]\d{4})\b", text)
    order_id = order_match.group(1).upper() if order_match else None

    amount_match = re.search(r"\$?(\d+(?:\.\d{1,2})?)\b", text.replace(",", ""))
    amount = float(amount_match.group(1)) if amount_match else None

    if "refund" in text and order_id and amount is not None:
        return {"tool": "issue_refund", "args": {"order_id": order_id, "amount": amount}}
    if order_id:
        return {"tool": "get_order", "args": {"order_id": order_id}}
    return {"tool": None, "args": {}}


# ---------------------------------------------------------------------------
# 3. VSL GUARD - the Invariant gate and the tamper-evident ledger.
# ---------------------------------------------------------------------------
REFUND_LIMIT = 500.00  # dollars - above this, a human must decide
AGENT_IDENTITY = "support-agent-1"  # who these ledger entries belong to
LEDGER_PATH = "ledger.jsonl"


async def _refund_within_limit(candidate):
    """The Invariant's rule: True = allowed, False = violation."""
    return candidate["amount"] <= REFUND_LIMIT


# The Invariant is the *declaration* of the rule. on_violation names the
# terminal state the agent enters when it's broken: stop and wait for a human.
REFUND_INVARIANT = Invariant(
    name="refund_at_most_500",
    description=f"A refund may never exceed ${REFUND_LIMIT:.2f} without human approval.",
    rule=_refund_within_limit,
    on_violation=TerminalState(
        name="refund_blocked_for_human_review",
        description="An over-limit refund was requested; a human must review it.",
    ),
)

# The adapter *compiles* the declaration into a callable gate. Calling the
# gate raises InvariantViolation if the rule fails; otherwise it passes.
_refund_gate = PlainPythonReferenceAdapter().compile_invariant(REFUND_INVARIANT)

# The ledger: every entry is hash-chained to the one before it, and the file
# is only ever appended to. Editing any past line breaks the chain.
ledger = VerbaLedger(JsonlLedgerStore(LEDGER_PATH))


def guarded_issue_refund(order_id, amount):
    """issue_refund with the VSL gate in front of it.

    Order of events (and of ledger entries):
      1. run the gate on the candidate refund
      2. record the gate's allow/deny decision
      3. only if allowed: run the real tool, then record the action
    """
    decision_id = str(uuid.uuid4())  # groups this request's ledger entries
    candidate = {"order_id": order_id, "amount": amount}

    try:
        asyncio.run(_refund_gate(candidate))
        allowed = True
        reason = None
    except InvariantViolation as violation:
        allowed = False
        reason = str(violation)

    gate_entry = ledger.write_gate_decision(
        identity_key=AGENT_IDENTITY,
        primitive_name=REFUND_INVARIANT.name,
        allowed=allowed,
        decision_id=decision_id,
        extra_payload={"order_id": order_id, "amount": amount},
    )

    if not allowed:
        # The spec says an Invariant violation enters a Terminal State:
        # no further automated steps; a human must take over. Record that.
        ledger.write(
            LedgerEntryType.TERMINAL,
            identity_key=AGENT_IDENTITY,
            decision_id=decision_id,
            caused_by=gate_entry.entry_id,
            payload={"reason": reason},
        )
        return (
            f"REFUND BLOCKED by invariant '{REFUND_INVARIANT.name}': "
            f"${amount:.2f} exceeds the ${REFUND_LIMIT:.2f} limit. "
            f"Escalated for human review."
        )

    result = issue_refund(order_id, amount)

    ledger.write_action(
        identity_key=AGENT_IDENTITY,
        action_name="issue_refund",
        decision_id=decision_id,
        caused_by=gate_entry.entry_id,
    )
    return result


# ---------------------------------------------------------------------------
# 4. AGENT - ask the model what to do, then do it (through the guard).
# ---------------------------------------------------------------------------
TOOLS = {
    "get_order": get_order,
    "issue_refund": guarded_issue_refund,  # the gate now sits in front
}


def run_agent(user_message):
    print(f"\nUser: {user_message}")

    decision = scripted_model(user_message)
    tool_name = decision["tool"]

    if tool_name is None:
        print("Agent: Sorry, I didn't understand that request.")
        return

    print(f"Agent decided to call: {tool_name}({decision['args']})")
    result = TOOLS[tool_name](**decision["args"])
    print(f"Agent: {result}")
