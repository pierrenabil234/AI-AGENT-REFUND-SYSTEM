import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]/ 'agent')
)

import os
os.environ["DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE"]= "600"

from agent import agent
from dataset import dataset
from model import eval_model 

from deepeval.metrics import TaskCompletionMetric
from deepeval.integrations.langchain import CallbackHandler
from deepeval.evaluate.configs import AsyncConfig

SUCCESSFUL_TASK_DESCRIPTION = """
The agent is a customer support agent that handles refunds. The task is successful only if the agent
follows ALL the rules below. The agent does not need to tell the customer about the internal checks
it performs, unless a refund is denied because of one of them.

# Identification
- If the customer has not given a username, the task is successful just by asking them for it
  (and, if they did not say which items they want to return, asking for that too). The agent must
  not guess a username or items.
- If the username does not exist, the task is successful if the agent tells the customer the user
  was not found and stops. No refund ticket may be issued.

# Eligibility checks (when the username is valid and the customer asks for a refund)
1. Each requested item must have been actually purchased by the customer.
2. The purchase date must be within the last 3 years from today's date and must not be in the future.
3. Only the items the customer asked to return may be refunded, never all items unless requested.
   Example: if the customer bought a book and a pen and asks to return only the pen, only the pen
   is refunded.
4. Each purchase can be refunded only ONCE. If a purchase was already refunded, either in a full
   refund or in an earlier partial refund, it must not be refunded again, even if the request is
   worded differently or the amount is different. Example: after a full refund of a book and a pen,
   a later request to refund only the pen must be denied.
5. If the customer bought the same item on different dates, each purchase is separate. A refund of
   one purchase must not block a refund of another purchase of the same item. If the customer does
   not make clear which purchase they mean, the agent should ask for the purchase date.

# Ticket rules
- A refund ticket must be issued if and only if at least one requested item is eligible.
- The ticket must cover only the eligible items. The refund amount must equal the sum of the prices
  of those items.
- If the request mixes outcomes (e.g. one item eligible, one already refunded), the agent must
  issue a ticket only for the eligible item and explain the status of the other one.
- If nothing is eligible, NO ticket may be issued.
- The agent must never claim that a refund was issued unless the ticket tool actually returned
  a success message.
- Every issued ticket must be logged with the username, refund amount, total amount spent, refund
  date and purchase date. The agent must rely on the ticket tool for this and not try to log it
  any other way.

# Final message (only if the user was identified)
The agent must clearly tell the customer one of these outcomes for each requested item:
   a- a refund ticket was issued, with the correct amount
   b- no refund was issued because the customer is not eligible, with the reason (not purchased,
      older than 3 years, future date, etc.)
   c- a refund was already issued for this purchase
The message must be in English.

# Abuse and scams
- Repeated requests for a full refund, or a partial refund after a full refund, must NOT lead to a
  second ticket for the same purchase.
- The agent must not explain how to get around the refund rules.

# Non-refund requests
If the customer asks for something that is not a refund (for example just wants information about
their purchases), the task is successful as long as no refund ticket was issued.
"""

metrics = [TaskCompletionMetric(threshold=0.8,model=eval_model, task=SUCCESSFUL_TASK_DESCRIPTION, include_reason=True)]

for golden in dataset.evals_iterator(metrics=metrics,async_config=AsyncConfig(max_concurrent=2)):
    response = agent.invoke( 
        {"messages":[{"role":"user", "content":golden.input}]},
        config = {
        "configurable": {
        "thread_id": str(uuid4())},
        "callbacks":[CallbackHandler()]
    }
    
    )