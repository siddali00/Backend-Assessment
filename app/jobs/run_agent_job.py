import os
from typing import Dict, Any, List

from app.agent.agent import Agent
from app.llm.gemini_llm import GeminiLLMClient, LLMInitializationError, LLMExecutionError

from app.tools.web_search import WebSearchTool
from app.tools.math_tool import MathTool
from app.tools.governance import GovernanceNoteTool


def get_llm():
    """
    Select LLM provider based on environment.
    Keeps the agent backend swappable.
    
    Currently supports Gemini LLM provider.
    
    Raises:
        LLMInitializationError: If LLM provider is not available or API keys are missing.
        ValueError: If unsupported LLM provider is specified.
    """
    provider = os.getenv("LLM_PROVIDER", "gemini")

    if provider == "gemini":
        return GeminiLLMClient()
    
    raise ValueError(f"Unsupported LLM provider: {provider}. Only 'gemini' is supported.")


def run_agent_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Orchestration-safe execution entry point.

    Designed to be callable from:
    - FastAPI
    - Trigger.dev
    - Cron jobs
    - Background workers
    
    Args:
        payload: Dictionary with 'goal', optional 'context', and optional 'tools' list
        
    Returns:
        Dictionary with 'status', 'output', and 'trace' on success.
        Dictionary with 'status' and 'error' on failure.
        
    Raises:
        ValueError: If required fields are missing or invalid.
        LLMInitializationError: If LLM client initialization fails.
        LLMExecutionError: If LLM execution fails.
    """

    goal: str = payload.get("goal")
    context: str = payload.get("context", "")
    requested_tools: List[str] | None = payload.get("tools")

    if not goal:
        raise ValueError("goal is required in request payload")

    # All available tools in the system
    try:
        all_tools = [
            WebSearchTool(),
            MathTool(),
            GovernanceNoteTool(),
        ]
    except ValueError as e:
        raise ValueError(
            f"Tool initialization failed: {str(e)}. "
            "Check that all required environment variables are set (SERPAPI_API_KEY)."
        ) from e

    # Tool registry for filtering
    tool_registry = {tool.name: tool for tool in all_tools}

    # Apply tool filtering if tools are specified
    if requested_tools:
        invalid_tools = [t for t in requested_tools if t not in tool_registry]
        if invalid_tools:
            available = list(tool_registry.keys())
            raise ValueError(
                f"Invalid tools requested: {invalid_tools}. "
                f"Available tools: {available}"
            )
        
        filtered_tools = [tool_registry[name] for name in requested_tools]
    else:
        filtered_tools = all_tools

    # Initialize LLM client and run agent
    try:
        llm = get_llm()
    except LLMInitializationError as e:
        raise
    except Exception as e:
        raise LLMInitializationError(
            f"Failed to initialize LLM: {str(e)}"
        ) from e

    # Create agent with filtered toolset
    agent = Agent(
        llm=llm,
        tools=filtered_tools
    )

    # Execute agent
    try:
        result = agent.run(
            goal=goal,
            context=context
        )
        return result
    except LLMExecutionError as e:
        raise
    except Exception as e:
        raise RuntimeError(
            f"Agent execution failed: {str(e)}"
        ) from e
