
from models import model
from tools import *
from langchain.agents import create_agent
from prompts import agent_system_prompt
from objects import Answer
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage, SystemMessage, AIMessage
from uuid import uuid4
from langchain.agents.structured_output import ToolStrategy


# Structured output model
structured_model = model.with_structured_output(
    Answer,
    method="json_schema"
)


# Agent initializat
agent = create_agent(
    model=model,
    system_prompt=agent_system_prompt ,
    tools=[
        calculate_the_correct_refund,
        get_user_purchase_history,
        issue_refund_ticket,
        check_current_date,
        refund_duplication_check,

    ],
    response_format=ToolStrategy(Answer),
    checkpointer=InMemorySaver()
)


def run_conversation():

    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    question = HumanMessage(
        content="I would like to request a refund."
    )

    conversation = True

    while conversation:

        # Run agent
        response = agent.invoke(
            {"messages": [question]},
            config=config
        )

        # Get the last assistant response
        last_message = next(
            (
                msg for msg in reversed(response["messages"])
                if isinstance(msg, AIMessage) and msg.content
            ),
            None
        )

        if last_message is None:
            print("No response generated.")
            break

        # Convert agent response to Pydantic object
        structured_response = structured_model.invoke([
            SystemMessage(content="""
                Format the assistant's response using the Answer schema.

                Always respond in English.

                Set conversation=True if more information is needed
                from the user.

                Set conversation=False if the refund decision
                has been finalized.
            """),
            HumanMessage(content=last_message.content)
        ])

        # Display response
        print("\nAgent:", structured_response.answer)

        conversation = structured_response.conversation

        if conversation:
            user_input = input("\nYou: ")
            question = HumanMessage(content=user_input)

    print("\nThe job is done!")


# run_conversation()
