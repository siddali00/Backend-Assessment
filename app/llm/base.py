from abc import ABC, abstractmethod
from typing import Dict, Any, List


class LLMClient(ABC):

    @abstractmethod
    def decide_next_step(
        self,
        goal: str,
        context: str,
        tools: List[Dict[str, Any]],
        trace: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        pass
