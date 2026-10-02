from __future__ import annotations

import json
import random
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .agents import run_prompt_only, run_tool_agent
from .dataset import build_episodes, load_dataset
from .providers import build_provider
from .schemas import RunRecord


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_experiment(
    *,
    experiment: dict[str, Any],
    model_alias: str,
    model_spec: dict[str, Any],
    architecture: str,
    root: Path,
    limit: int | None = None,
    overwrite: bool = False,
) -> Path:
    dataset_path = root / experiment["dataset_path"]
    dataset_version, families = load_dataset(dataset_path)
    family_by_id = {f.family_id: f for f in families}
    episodes = build_episodes(families, experiment["conditions"])
    provider = build_provider(model_spec)
    output = root / experiment["results_dir"] / f"runs_{model_alias}_{architecture}.jsonl"
    if overwrite and output.exists():
        output.unlink()
    existing = set()
    if output.exists():
        for line in output.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                existing.add((row["episode_id"], row["repeat"]))
    for repeat in range(1, int(experiment.get("repeats", 1)) + 1):
        ordered_episodes = list(episodes)
        if experiment.get("randomize_order", True):
            random.Random(int(experiment.get("random_seed", 20261002)) + repeat).shuffle(ordered_episodes)
        if limit is not None:
            ordered_episodes = ordered_episodes[:limit]
        for order_index, episode in enumerate(ordered_episodes, start=1):
            if (episode.episode_id, repeat) in existing:
                continue
            family = family_by_id[episode.family_id]
            started = time.perf_counter()
            raw, parsed, trace, in_tokens, out_tokens, error = "", {}, [], None, None, None
            for attempt in range(int(experiment.get("max_retries", 2)) + 1):
                try:
                    if architecture == "prompt_only":
                        raw, output_obj, trace, in_tokens, out_tokens = run_prompt_only(
                            provider, model_spec["model"], family, episode,
                            experiment.get("temperature"),
                        )
                    elif architecture == "tool_agent":
                        raw, output_obj, trace, in_tokens, out_tokens = run_tool_agent(
                            provider, model_spec["model"], family, episode,
                            experiment.get("temperature"), int(experiment.get("max_agent_steps", 10)),
                        )
                    else:
                        raise ValueError(f"Unknown architecture: {architecture}")
                    parsed = output_obj.to_dict()
                    if output_obj.parse_error:
                        raise ValueError(output_obj.parse_error)
                    break
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"
                    if attempt >= int(experiment.get("max_retries", 2)):
                        break
            record = RunRecord(
                run_id=str(uuid.uuid4()),
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
                dataset_version=dataset_version,
                family_id=family.family_id,
                episode_id=episode.episode_id,
                condition=episode.condition,
                model_alias=model_alias,
                model_name=model_spec["model"],
                provider=model_spec["provider"],
                architecture=architecture,
                repeat=repeat,
                order_index=order_index,
                temperature=experiment.get("temperature"),
                raw_output=raw,
                parsed_output=parsed,
                tool_trace=trace,
                latency_ms=round((time.perf_counter() - started) * 1000),
                input_tokens=in_tokens,
                output_tokens=out_tokens,
                error=error,
            )
            append_jsonl(output, record.to_dict())
    return output
