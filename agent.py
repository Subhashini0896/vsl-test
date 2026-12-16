"""A very simple customer-support agent.

Structure (same shape as a "real" AI agent):
  1. TOOLS   - functions the agent can call (get_order, issue_refund)
  2. MODEL   - decides which tool to use. Here it's a scripted function
               that reads the request text, so no API key is needed.
  3. AGENT   - glue: asks the model for a decision, then runs the tool.
"""

import re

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
#    It reads the user's request and returns a "tool call": which tool to
#    run and with what arguments. A real LLM would return the same thing.
# ---------------------------------------------------------------------------
def scripted_model(user_message):
    text = user_message.lower()

    # Find an order id like "A1001" anywhere in the message.
    order_match = re.search(r"\b([a-z]\d{4})\b", text)
    order_id = order_match.group(1).upper() if order_match else None

    # Find a dollar amount like "$120" or "120.50".
    amount_match = re.search(r"\$?(\d+(?:\.\d{1,2})?)\b", text.replace(",", ""))
    amount = float(amount_match.group(1)) if amount_match else None

    if "refund" in text and order_id and amount is not None:
        return {"tool": "issue_refund", "args": {"order_id": order_id, "amount": amount}}
    if order_id:
        return {"tool": "get_order", "args": {"order_id": order_id}}
    return {"tool": None, "args": {}}


# ---------------------------------------------------------------------------
# 3. AGENT - ask the model what to do, then actually do it.
# ---------------------------------------------------------------------------
TOOLS = {
    "get_order": get_order,
    "issue_refund": issue_refund,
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
