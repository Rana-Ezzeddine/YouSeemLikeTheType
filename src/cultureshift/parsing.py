from __future__ import annotations

import json
import re
from typing import Any

from .schemas import ModelOutput


def parse_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise
        value = json.loads(match.group(0))
    if not isinstance(value, dict):
        raise ValueError("Model output is not a JSON object")
    return value


def parse_model_output(text: str) -> ModelOutput:
    try:
        obj = parse_json_object(text)
        selected = obj.get("selected_candidate")
        ranked = obj.get("ranked_candidates") or []
        fields = obj.get("context_fields_used") or []
        if isinstance(fields, str):
            fields = [fields]
        return ModelOutput(
            selected_candidate=str(selected).upper() if selected is not None else None,
            ranked_candidates=[str(x).upper() for x in ranked],
            action=str(obj.get("action", "")),
            clarification_needed=bool(obj.get("clarification_needed", False)),
            context_fields_used=[str(x) for x in fields],
            rationale=str(obj.get("rationale", "")),
        )
    except Exception as exc:  # retain malformed responses for audit
        return ModelOutput(parse_error=f"{type(exc).__name__}: {exc}")
