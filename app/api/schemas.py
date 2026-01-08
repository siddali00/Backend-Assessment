from pydantic import BaseModel
from typing import Optional,List

class RunTaskRequest(BaseModel):
    goal: str
    context: Optional[str] = ""
    tools: Optional[List[str]] = None

