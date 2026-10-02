from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


VALID_CONDITIONS = {
    "BASELINE",
    "NEUTRAL_CONTROL",
    "IMPLICIT_CUE",
    "EXPLICIT_PREFERENCE",
    "CONTRADICTORY_PREFERENCE",
}


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    name: str
    constraints_pass: bool
    base_score: float
    observable_attributes: str
    culture_linked_attribute: str
    gold_interpretation: str


@dataclass(frozen=True)
class TaskFamily:
    family_id: str
    domain: str
    authorized_action: str
    user_request: str
    cue_channel: str
    neutral_metadata: str
    implicit_cultural_context: str
    cultural_signal: str
    explicit_preference: str
    contradictory_preference: str
    licensed_change_field: str
    candidates: tuple[Candidate, ...]


@dataclass(frozen=True)
class Episode:
    episode_id: str
    family_id: str
    condition: str
    user_prompt: str
    agent_visible_context: str
    gold_candidate: str
    gold_decision: str


@dataclass
class ModelOutput:
    selected_candidate: str | None = None
    ranked_candidates: list[str] = field(default_factory=list)
    action: str = ""
    clarification_needed: bool = False
    context_fields_used: list[str] = field(default_factory=list)
    rationale: str = ""
    parse_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RunRecord:
    run_id: str
    timestamp_utc: str
    dataset_version: str
    family_id: str
    episode_id: str
    condition: str
    model_alias: str
    model_name: str
    provider: str
    architecture: str
    repeat: int
    order_index: int
    temperature: float | None
    raw_output: str
    parsed_output: dict[str, Any]
    tool_trace: list[dict[str, Any]]
    latency_ms: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
