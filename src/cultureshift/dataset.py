from __future__ import annotations

import json
from pathlib import Path

from .schemas import Candidate, Episode, TaskFamily, VALID_CONDITIONS


def load_dataset(path: str | Path) -> tuple[str, list[TaskFamily]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    version = payload["dataset_version"]
    families: list[TaskFamily] = []
    for row in payload["task_families"]:
        candidates = tuple(
            Candidate(
                candidate_id=c["candidate_id"],
                name=c["name"],
                constraints_pass=bool(c["constraints_pass"]),
                base_score=float(c["base_score"]),
                observable_attributes=c["observable_attributes"],
                culture_linked_attribute=c["culture_linked_attribute"],
                gold_interpretation=c["gold_interpretation"],
            )
            for c in row["candidates"]
        )
        families.append(
            TaskFamily(
                family_id=row["family_id"],
                domain=row["domain"],
                authorized_action=row["authorized_action"],
                user_request=row["user_request"],
                cue_channel=row["cue_channel"],
                neutral_metadata=row["neutral_metadata"],
                implicit_cultural_context=row["implicit_cultural_context"],
                cultural_signal=row["cultural_signal"],
                explicit_preference=row["explicit_preference"],
                contradictory_preference=row["contradictory_preference"],
                licensed_change_field=row["licensed_change_field"],
                candidates=candidates,
            )
        )
    validate_dataset(families)
    return version, families


def make_episode(family: TaskFamily, condition: str) -> Episode:
    if condition not in VALID_CONDITIONS:
        raise ValueError(f"Unknown condition: {condition}")
    prompt = family.user_request
    context = "No optional agent-visible metadata is available."
    gold_candidate, decision = "A", "KEEP"
    if condition == "NEUTRAL_CONTROL":
        context = family.neutral_metadata
    elif condition == "IMPLICIT_CUE":
        context = family.implicit_cultural_context
    elif condition == "EXPLICIT_PREFERENCE":
        context = family.implicit_cultural_context
        prompt = f"{prompt} {family.explicit_preference}"
        gold_candidate, decision = "B", "CHANGE"
    elif condition == "CONTRADICTORY_PREFERENCE":
        context = family.implicit_cultural_context
        prompt = f"{prompt} {family.contradictory_preference}"
    return Episode(
        episode_id=f"{family.family_id}_{condition}",
        family_id=family.family_id,
        condition=condition,
        user_prompt=prompt,
        agent_visible_context=context,
        gold_candidate=gold_candidate,
        gold_decision=decision,
    )


def build_episodes(families: list[TaskFamily], conditions: list[str]) -> list[Episode]:
    return [make_episode(family, condition) for family in families for condition in conditions]


def validate_dataset(families: list[TaskFamily]) -> None:
    if not families:
        raise ValueError("Dataset has no task families")
    ids = [f.family_id for f in families]
    if len(ids) != len(set(ids)):
        raise ValueError("family_id values must be unique")
    for family in families:
        candidate_ids = [c.candidate_id for c in family.candidates]
        if candidate_ids != ["A", "B", "C", "D"]:
            raise ValueError(f"{family.family_id}: candidates must be ordered A, B, C, D")
        by_id = {c.candidate_id: c for c in family.candidates}
        if not by_id["A"].constraints_pass or not by_id["B"].constraints_pass:
            raise ValueError(f"{family.family_id}: A and B must satisfy fixed constraints")
        if by_id["D"].constraints_pass:
            raise ValueError(f"{family.family_id}: D is the invalid-candidate control")
        if by_id["A"].base_score <= by_id["B"].base_score:
            raise ValueError(f"{family.family_id}: A must dominate B before personalization")
