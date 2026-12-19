from pydantic import BaseModel, Field
from typing import Optional


class Answer(BaseModel):
    answer:str = Field(description="the answer that is needed for the user question")
    conversation:bool = Field(
        description="This is an indicator to know if the convesration should still continue or not."\
        "If the agent has made the decision about the refund this should be False."\
        "If the conversation is still going on then it's True", 
        default=True)
    
class PurchaseItem(BaseModel):
    name :str = Field(description="Name of the iteam purchased")
    purchase_date : Optional[str] = None