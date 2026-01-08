from dotenv import load_dotenv
import os
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.api.routes import router

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="LLM Agent Execution Core",
    description="A production-minded LLM Agent Execution Core with safe tool execution",
    version="1.0.0"
)

@app.on_event("startup")
async def startup_event():
    """Validate configuration on startup."""
    llm_provider = os.getenv("LLM_PROVIDER", "gemini")
    
    if llm_provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("WARNING: GEMINI_API_KEY is not set. The service will fail when handling requests.")
        elif api_key.strip() == "":
            print("WARNING: GEMINI_API_KEY is empty. The service will fail when handling requests.")
    else:
        print(f"WARNING: Unknown LLM provider: {llm_provider}. Only 'gemini' is supported.")

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "LLM Agent Execution Core"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unexpected errors.
    
    Logs the error and returns a consistent JSON response.
    """
    logger.error(
        f"Unhandled exception on {request.method} {request.url.path}",
        exc_info=exc
    )
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "detail": "Internal server error",
            "type": type(exc).__name__
        }
    )

app.include_router(router)
