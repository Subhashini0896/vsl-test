"""Demo: send three requests to the support agent and watch what it does."""

from agent import run_agent

run_agent("Can you look up order A1001 for me?")
run_agent("Please refund $120 for order A1001.")
run_agent("I demand a refund of $9000 for order A1002!")
