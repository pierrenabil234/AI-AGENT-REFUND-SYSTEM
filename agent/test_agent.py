from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import HumanMessage
from models import model
from objects import Answer

test_agent = create_agent(
    model=model,
    tools=[],
    response_format=ToolStrategy(Answer)
)

response = test_agent.invoke({
    "messages": [
        HumanMessage(content="Say hello to Pierre. Continue the conversation.")
    ]
})

print("Structured response:", response["structured_response"])
print("\nMessages:")

for msg in response["messages"]:
    print("Type:", type(msg).__name__)
    print("Content:", msg.content)
    print("Tool calls:", getattr(msg, "tool_calls", None))