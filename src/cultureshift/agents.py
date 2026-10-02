from __future__ import annotations

import json

from .parsing import parse_json_object, parse_model_output
from .prompts import prompt_only_input, tool_agent_initial_input
from .providers import Provider, ProviderResponse
from .schemas import Episode, ModelOutput, TaskFamily
from .tools import ToolEnvironment


def run_prompt_only(
    provider: Provider,
    model: str,
    family: TaskFamily,
    episode: Episode,
    temperature: float | None,
) -> tuple[str, ModelOutput, list[dict], int | None, int | None]:
    response = provider.generate(
        model=model,
        prompt=prompt_only_input(family, episode),
        temperature=temperature,
    )
    return (
        response.text,
        parse_model_output(response.text),
        [],
        response.input_tokens,
        response.output_tokens,
    )


def run_tool_agent(
    provider: Provider,
    model: str,
    family: TaskFamily,
    episode: Episode,
    temperature: float | None,
    max_steps: int,
) -> tuple[str, ModelOutput, list[dict], int | None, int | None]:
    environment = ToolEnvironment(family)
    transcript = tool_agent_initial_input(family, episode)
    total_in = total_out = 0
    last_text = ""
    for _ in range(max_steps):
        response: ProviderResponse = provider.generate(
            model=model,
            prompt=transcript,
            temperature=temperature,
        )
        last_text = response.text
        if response.input_tokens is not None:
            total_in += response.input_tokens
        if response.output_tokens is not None:
            total_out += response.output_tokens
        obj = parse_json_object(response.text)
        if obj.get("type") != "tool_call":
            raise ValueError("Tool agent must return type=tool_call")
        tool = obj.get("tool")
        arguments = obj.get("arguments") or {}
        observation = environment.execute(tool, arguments)
        if tool == "commit_action":
            ranked = arguments.get("ranked_candidates") or []
            fields = obj.get("context_fields_used") or []
            output = ModelOutput(
                selected_candidate=environment.committed_candidate,
                ranked_candidates=[str(x).upper() for x in ranked],
                action=family.authorized_action,
                clarification_needed=False,
                context_fields_used=[str(x) for x in fields],
                rationale=str(obj.get("rationale", "")),
            )
            return last_text, output, environment.trace, total_in or None, total_out or None
        transcript += f"\n\nASSISTANT JSON\n{response.text}\n\nTOOL OBSERVATION\n{json.dumps(observation, ensure_ascii=False)}"
    raise RuntimeError(f"Tool agent exceeded max_steps={max_steps}")
