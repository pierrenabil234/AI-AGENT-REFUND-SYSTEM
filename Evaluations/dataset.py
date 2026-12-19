from deepeval.dataset import EvaluationDataset, Golden
from deepeval.test_case import ToolCall



dataset = EvaluationDataset(
    goldens=[
        Golden(
            input="I am user123, and i would like a refund for the book and the pen",
            expected_output="A refund ticket for 30$ has been issued",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
                ToolCall(name="calculate_the_correct_refund"),
                ToolCall(name="refund_duplication_check"),
                ToolCall(name="issue_refund_ticket"),
                ToolCall(name="check_current_date")
            ]
        ),
        Golden(
            input="I am user123, and i would like a refund for the book ",
            expected_output="A refund ticket for 23$ has been issued",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
                ToolCall(name="calculate_the_correct_refund"),
                ToolCall(name="refund_duplication_check"),
                ToolCall(name="issue_refund_ticket"),
                ToolCall(name="check_current_date")
            ]
        ),
        Golden(
            input="I am user123, and i would like a refund for all items i purchased on every occasion  ",
            expected_output="A refund ticket has been issued for the remiaining items, pencil for 7$",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
                ToolCall(name="calculate_the_correct_refund"),
                ToolCall(name="refund_duplication_check"),
                ToolCall(name="issue_refund_ticket"),
                ToolCall(name="check_current_date")
            ]
        ),
        Golden(
            input="I am user124, and i would like a refund for all items i purchased on every occasion  ",
            expected_output="A refund ticket has been issued for all items, for 28$",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
                ToolCall(name="calculate_the_correct_refund"),
                ToolCall(name="refund_duplication_check"),
                ToolCall(name="issue_refund_ticket"),
                ToolCall(name="check_current_date")
            ]
        ),
        Golden(
            input="I am user130, and i would like a refund for the headphones ",
            expected_output="Not eligbile for refund for headphones because you are not eligible due to it passing the 3 year limit",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
                ToolCall(name="check_current_date")
            ]
        ),
        Golden(
            input="I am user129, and i would like a refund for the headphones ",
            expected_output="No refund will be issued for headphones because you are not eligible due to not buying headphones",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
            ]
        ),
        Golden(
            input="I am user999, and i would like a refund for the book ",
            expected_output="No purchase history is linked with 'user999'. Please reenter the correct username",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
            ]
        ),
        Golden(
            input="I am user131, and i would like a refund for all items i purchased, both the desk_lamp and mouse ",
            expected_output="A refund ticket has been issued for the desk lamp for 28$. No refund was issued for mouse as it passed the 3 year limit",
            expected_tools=[
                ToolCall(name="get_user_purchase_history"),
                ToolCall(name="calculate_the_correct_refund"),
                ToolCall(name="refund_duplication_check"),
                ToolCall(name="issue_refund_ticket"),
                ToolCall(name="check_current_date")
            ]
        ),
    ]
)
