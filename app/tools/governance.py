from .base import Tool
from app.store import governance_notes


class GovernanceNoteTool(Tool):
    name = "GovernanceNoteTool"
    description = "Append governance notes to a proposal"
    input_schema = {
        "proposal_id": "string",
        "note": "string"
    }

    def run(self, arguments):
        """Append a governance note to a proposal.
        
        Args:
            arguments: Dict with 'proposal_id' and 'note'
            
        Returns:
            Dict with status and note details
            
        Raises:
            ValueError: If proposal_id or note are missing/invalid
        """
        proposal_id = arguments.get("proposal_id", "").strip()
        note = arguments.get("note", "").strip()

        if not proposal_id:
            raise ValueError("proposal_id is required and cannot be empty")
        if not note:
            raise ValueError("note is required and cannot be empty")

        try:
            governance_notes[proposal_id].append(note)
            return {
                "status": "saved",
                "proposal_id": proposal_id,
                "note_length": len(note),
                "total_notes": len(governance_notes[proposal_id])
            }
        except Exception as e:
            raise ValueError(f"Failed to save governance note: {str(e)}")
