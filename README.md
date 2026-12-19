# Refund Support Agent

A customer-support agent that handles refund requests. It looks up a customer's purchase history, checks each requested item against the refund rules, and issues a refund ticket only for items that are eligible. It runs entirely on a local model (qwen2 through Ollama), with no paid APIs.

The project also includes an evaluation suite built on DeepEval that tests the agent's answers, its tool calls, and its plans.

## What it does

Given a message like "I am user123, and I would like a refund for the book and the pen," the agent:

1. Asks for the username or the items if either is missing.
2. Gets today's date.
3. Loads the customer's purchase history.
4. Checks each requested item against the refund rules.
5. Checks whether the item was already refunded.
6. Calculates the refund total for the eligible items only.
7. Issues one ticket for the eligible items and logs each refunded purchase to `tickets.csv`.
8. Tells the customer what happened to each item, with the reason for any refusal.

## Refund rules

- An item must have been purchased by the customer.
- The purchase date must be within the last 3 years and not in the future.
- Only the items the customer asked to return are refunded.
- Each purchase can be refunded only once, even if the request is worded differently or the amount changes.
- If the customer bought the same item on several dates and does not say which one, the agent asks for the date.
- A ticket is issued only if at least one requested item is eligible.

The business rules are enforced in `tools.py`, not only in the prompt. If the model asks for an ineligible refund, the tool refuses it.

## Tools

| Tool | Purpose |
|---|---|
| `check_current_date` | Returns today's date |
| `get_user_purchase_history` | Returns a customer's purchases and whether each was already refunded |
| `refund_duplication_check` | Reports which requested items were already refunded |
| `calculate_the_correct_refund` | Validates the requested items and returns the eligible items and total |
| `issue_refund_ticket` | Validates again, writes the ticket, and logs one row per refunded purchase |

## Project structure

```
refund-agent/
├── agent/
│   ├── agent.py        # Agent setup and the interactive conversation loop
│   ├── tools.py        # Tools and refund rules
│   ├── prompts.py      # System prompt and required workflow
│   ├── objects.py      # Pydantic models (Answer, PurchaseItem)
│   ├── models.py       # Local qwen2 model via Ollama
│   ├── data.py         # Sample customers and purchases
│   └── tickets.csv     # Refund ledger (written by the agent)
└── evals/
    ├── dataset.py      # Test cases (inputs, expected outputs, expected tools)
    ├── model.py        # Local judge model
    ├── eval_all.py     # Runs all seven metrics
    └── ...             # Individual metric scripts
```

