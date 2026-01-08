from typing import List, Dict, Any
from app.agent.trace import ExecutionTrace
from app.llm.base import LLMClient
from app.tools.base import Tool


class Agent:
    """
    Agent that executes a reasoning loop with tool calls.
    
    The agent decides whether to call tools or return a final answer
    based on LLM guidance, maintaining a step-by-step execution trace.
    """
    
    def __init__(self, llm: LLMClient, tools: List[Tool]):
        """
        Initialize agent with LLM client and available tools.
        
        Args:
            llm: LLMClient implementation for decision making
            tools: List of Tool implementations available to the agent
        """
        self.llm = llm
        self.tools = {tool.name: tool for tool in tools}

    def run(self, goal: str, context: str = "") -> Dict[str, Any]:
        """
        Execute the agent reasoning loop until a final answer is reached.
        
        Args:
            goal: The user's goal or task
            context: Optional additional context
            
        Returns:
            Dictionary with:
            - status: "success" or "error"
            - output: Final answer or error message
            - trace: List of execution steps
            
        Raises:
            KeyError: If tool name in decision doesn't exist
            Exception: If tool execution fails
        """
        trace = ExecutionTrace()
        max_iterations = 10
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            
            try:
                decision = self.llm.decide_next_step(
                    goal=goal,
                    context=context,
                    tools=[
                        {
                            "name": t.name,
                            "description": t.description,
                            "input_schema": t.input_schema
                        } for t in self.tools.values()
                    ],
                    trace=trace.export()
                )
                # Validate decision structure
                if not isinstance(decision, dict):
                    raise ValueError("LLM decision must be a dictionary")
                if "action" not in decision:
                    raise ValueError("LLM decision missing 'action' field")
                
                action = decision.get("action")
                if action not in ["tool_call", "final"]:
                    raise ValueError(f"Invalid action '{action}'. Must be 'tool_call' or 'final'")
                # Validate decision structure
                if not isinstance(decision, dict):
                    raise ValueError("LLM decision must be a dictionary")
                if "action" not in decision:
                    raise ValueError("LLM decision missing 'action' field")
                
                action = decision.get("action")
                if action not in ["tool_call", "final"]:
                    raise ValueError(f"Invalid action '{action}'. Must be 'tool_call' or 'final'")

                trace.add({"decision": decision})

                if decision["action"] == "final":
                    return {
                        "status": "success",
                        "output": decision.get("output"),
                        "trace": trace.export()
                    }

                if decision["action"] == "tool_call":
                    tool_name = decision.get("tool")
                    if tool_name not in self.tools:
                        error_msg = f"Tool '{tool_name}' not found. Available tools: {list(self.tools.keys())}"
                        trace.add({
                            "error": error_msg,
                            "tool": tool_name
                        })
                        continue
                    
                    tool = self.tools[tool_name]
                    try:
                        result = tool.run(decision["arguments"])
                        trace.add({
                            "tool": tool_name,
                            "input": decision["arguments"],
                            "output": result
                        })
                    except Exception as e:
                        error_msg = f"Tool '{tool_name}' execution failed: {str(e)}"
                        trace.add({
                            "tool": tool_name,
                            "error": error_msg
                        })
                        continue
            except Exception as e:
                return {
                    "status": "error",
                    "output": f"Agent execution failed: {str(e)}",
                    "trace": trace.export()
                }

        return {
            "status": "error",
            "output": f"Max iterations ({max_iterations}) reached",
            "trace": trace.export()
        }
