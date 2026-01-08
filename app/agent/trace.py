from typing import List, Dict, Any


class ExecutionTrace:
    def __init__(self):
        self.steps: List[Dict[str, Any]] = []

    def add(self, entry: Dict[str, Any]):
        self.steps.append(entry)

    def export(self):
        return self.steps
