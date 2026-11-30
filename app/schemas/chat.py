from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    question: str = Field(..., max_length=1000, description="用户提问")