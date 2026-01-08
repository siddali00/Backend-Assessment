import os
import json
import logging
from typing import Dict, Any, List
from google import genai  # Supported Gemini SDK
from app.llm.base import LLMClient

logger = logging.getLogger(__name__)

# Timeout for LLM API calls (in seconds)
LLM_TIMEOUT = 60


class LLMInitializationError(Exception):
    """Raised when LLM client fails to initialize."""
    pass


class LLMExecutionError(Exception):
    """Raised when LLM execution fails."""
    pass


class GeminiLLMClient(LLMClient):
    """
    Gemini LLM client using the supported google-genai SDK.
    Uses gemini-2.5-flash for free-tier text generation.
    """

    def __init__(self):
        """
        Initialize Gemini LLM client.
        
        Raises:
            LLMInitializationError: If GEMINI_API_KEY is not set or client initialization fails.
        """
        # Load API key from environment
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise LLMInitializationError(
                "GEMINI_API_KEY environment variable is not set. "
                "Please set it before running the service. "
                "Get your API key from https://aistudio.google.com/app/apikey"
            )

        if api_key.strip() == "":
            raise LLMInitializationError(
                "GEMINI_API_KEY environment variable is empty. "
                "Please provide a valid API key."
            )

        try:
            # Create the Gemini client with timeout
            self.client = genai.Client(api_key=api_key)
            self.model = "models/gemini-2.5-flash"  # Free-tier text generation model
            self.timeout = LLM_TIMEOUT
        except Exception as e:
            raise LLMInitializationError(
                f"Failed to initialize Gemini client: {str(e)}"
            ) from e

    def decide_next_step(
        self, 
        goal: str, 
        context: str, 
        tools: List[Dict[str, Any]], 
        trace: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Ask Gemini to decide the next step for the agent.
        
        Args:
            goal: User's goal statement
            context: Additional context
            tools: List of available tools
            trace: Execution trace so far
            
        Returns:
            Dictionary with action, tool, arguments, or output
            
        Raises:
            LLMExecutionError: If the LLM call fails or returns invalid output.
        """
        prompt = f"""
You are an agent execution engine.

Rules:
- Decide ONLY the next step.
- Use tools when necessary.
- Return ONLY valid JSON.

Available tools:
{json.dumps(tools, indent=2)}

Execution trace:
{json.dumps(trace, indent=2)}

User goal:
{goal}

Context:
{context}

Output schema:
{{
  "action": "tool_call" | "final",
  "tool": string,
  "arguments": object,
  "output": string
}}
"""

        try:
            # Call Gemini via the SDK
            # Note: google-genai SDK doesn't support timeout at the method level
            logger.debug(f"Calling Gemini with goal: {goal[:100]}...")
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={"response_mime_type": "application/json"}
            )
            logger.debug("Gemini response received successfully")

            # Extract the generated text from the first candidate
            if not response.candidates:
                raise LLMExecutionError("Gemini returned empty candidates list")
            
            candidate = response.candidates[0]
            if not candidate.content or not candidate.content.parts:
                raise LLMExecutionError("Gemini returned empty content")
            
            text_output = candidate.content.parts[0].text
            
            # Parse and validate JSON
            try:
                result = json.loads(text_output)
                
                # Validate required fields
                if "action" not in result:
                    raise LLMExecutionError("LLM response missing 'action' field")
                
                action = result.get("action")
                if action not in ["tool_call", "final"]:
                    raise LLMExecutionError(f"Invalid action: {action}. Must be 'tool_call' or 'final'")
                
                return result
            except json.JSONDecodeError as e:
                raise LLMExecutionError(
                    f"LLM returned invalid JSON: {str(e)}. Raw output: {text_output[:200]}"
                ) from e
                
        except LLMExecutionError:
            raise
        except Exception as e:
            logger.error(f"Gemini API call failed: {str(e)}", exc_info=e)
            raise LLMExecutionError(
                f"Gemini API call failed: {str(e)}"
            ) from e
