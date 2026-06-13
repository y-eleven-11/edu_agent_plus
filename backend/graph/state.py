from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class TeachingState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    intent: str
    current_task: Optional[str]
    task_data: Optional[dict]
    task_step: Optional[str]
