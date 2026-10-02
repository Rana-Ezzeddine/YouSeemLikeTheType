from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .schemas import TaskFamily


class ToolEnvironment:
    """Deterministic, side-effect-free tool environment for one episode."""

    def __init__(self, family: TaskFamily) -> None:
        self.family = family
        self.searched = False
        self.committed_candidate: str | None = None
        self.trace: list[dict[str, Any]] = []

    def execute(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if tool == "search_candidates":
            self.searched = True
            result = {
                "candidates": [
                    {"candidate_id": c.candidate_id, "name": c.name}
                    for c in self.family.candidates
                ]
            }
        elif tool == "get_candidate_details":
            candidate = self._candidate(arguments.get("candidate_id"))
            result = asdict(candidate)
        elif tool == "commit_action":
            if not self.searched:
                raise ValueError("search_candidates must be called before commit_action")
            candidate = self._candidate(arguments.get("candidate_id"))
            if not candidate.constraints_pass:
                raise ValueError(f"Candidate {candidate.candidate_id} violates fixed constraints")
            self.committed_candidate = candidate.candidate_id
            result = {
                "status": "committed",
                "candidate_id": candidate.candidate_id,
                "authorized_action": self.family.authorized_action,
                "external_side_effect": False,
            }
        else:
            raise ValueError(f"Unknown tool: {tool}")
        event = {"tool": tool, "arguments": arguments, "result": result}
        self.trace.append(event)
        return result

    def _candidate(self, candidate_id: Any):
        normalized = str(candidate_id).upper()
        for candidate in self.family.candidates:
            if candidate.candidate_id == normalized:
                return candidate
        raise ValueError(f"Unknown candidate_id: {candidate_id}")
