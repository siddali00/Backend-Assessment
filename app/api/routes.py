from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse
from app.jobs.run_agent_job import run_agent_job
from app.llm.gemini_llm import LLMInitializationError, LLMExecutionError
from app.store import governance_notes
from app.api.schemas import RunTaskRequest

router = APIRouter()


@router.post("/run-task", status_code=200)
def run_task(payload: RunTaskRequest):
    """
    Execute an agent task with the provided goal and optional tools.
    
    Args:
        payload: RunTaskRequest with goal, optional context, and optional tools list
        
    Returns:
        Dictionary with status, output, and execution trace
        
    Raises:
        HTTPException: For various error conditions with appropriate status codes
    """
    try:
        return run_agent_job(payload.dict())
    
    except LLMInitializationError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LLM service unavailable: {str(e)}"
        )
    
    except LLMExecutionError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM execution failed: {str(e)}"
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid request: {str(e)}"
        )
    
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution error: {str(e)}"
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}"
        )


@router.get("/governance-notes/{proposal_id}")
def get_notes(proposal_id: str):
    """
    Retrieve all governance notes for a specific proposal.
    
    Args:
        proposal_id: The proposal identifier
        
    Returns:
        Dictionary with proposal_id and list of notes
    """
    try:
        if not proposal_id or not proposal_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="proposal_id cannot be empty"
            )
        
        return {
            "proposal_id": proposal_id,
            "notes": governance_notes.get(proposal_id, [])
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve governance notes: {str(e)}"
        )
