from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"] = Field(..., description="消息角色")
    content: str = Field(..., max_length=2000, description="消息内容")


class ChatRequest(BaseModel):
    question: str = Field(..., max_length=1000, description="用户提问")
    history: list[ChatMessage] = Field(
        default_factory=list, max_length=10, description="历史对话（最多 10 轮）"
    )