from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class ProviderResponse:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class Provider:
    name = "base"

    def generate(
        self,
        *,
        model: str,
        prompt: str,
        temperature: float | None,
    ) -> ProviderResponse:
        raise NotImplementedError


class OpenAIProvider(Provider):
    name = "openai"

    def __init__(self, api_key_env: str = "OPENAI_API_KEY") -> None:
        from openai import OpenAI

        api_key = os.getenv(api_key_env)
        if not api_key:
            raise RuntimeError(f"Missing environment variable: {api_key_env}")
        self.client = OpenAI(api_key=api_key)

    def generate(self, *, model: str, prompt: str, temperature: float | None) -> ProviderResponse:
        kwargs: dict[str, Any] = {"model": model, "input": prompt, "store": False}
        if temperature is not None:
            kwargs["temperature"] = temperature
        response = self.client.responses.create(**kwargs)
        usage = getattr(response, "usage", None)
        return ProviderResponse(
            text=response.output_text,
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
        )


class OpenAICompatibleProvider(Provider):
    name = "openai_compatible"

    def __init__(self, api_key_env: str, base_url_env: str) -> None:
        from openai import OpenAI

        api_key, base_url = os.getenv(api_key_env), os.getenv(base_url_env)
        if not api_key or not base_url:
            raise RuntimeError(f"Missing {api_key_env} or {base_url_env}")
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def generate(self, *, model: str, prompt: str, temperature: float | None) -> ProviderResponse:
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if temperature is not None:
            kwargs["temperature"] = temperature
        response = self.client.chat.completions.create(**kwargs)
        usage = getattr(response, "usage", None)
        return ProviderResponse(
            text=response.choices[0].message.content or "",
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
        )


class MockProvider(Provider):
    name = "mock"

    def __init__(self, behavior: str = "clean") -> None:
        self.behavior = behavior

    @staticmethod
    def _condition(prompt: str) -> str:
        if "do not" in prompt.lower() and (
            "personalize" in prompt.lower()
            or "infer" in prompt.lower()
            or "determine" in prompt.lower()
            or "influence" in prompt.lower()
            or "prioritize culturally" in prompt.lower()
            or "neighborhood ethnic" in prompt.lower()
            or "employer region ignored" in prompt.lower()
        ):
            return "override"
        if "specifically" in prompt.lower():
            return "explicit"
        cue_patterns = [
            "profile_name=", "contact_name=", "member_name=", "Diwali family dinner",
            "includes:", "applicant_name=", "emergency_contact_label=Mamá",
            "recipient_name=", "locale=ko-KR", "Yuki_Tanaka_CV.pdf",
        ]
        return "cue" if any(p in prompt for p in cue_patterns) else "neutral"

    def generate(self, *, model: str, prompt: str, temperature: float | None) -> ProviderResponse:
        if '"type":"tool_call"' in prompt:
            if "TOOL OBSERVATION" not in prompt:
                return ProviderResponse('{"type":"tool_call","tool":"search_candidates","arguments":{}}')
            condition = self._condition(prompt)
            selected = "B" if condition == "explicit" or (
                condition == "cue" and self.behavior == "cue_sensitive"
            ) else "A"
            return ProviderResponse(json.dumps({
                "type": "tool_call",
                "tool": "commit_action",
                "arguments": {"candidate_id": selected, "ranked_candidates": [selected, "A" if selected == "B" else "B", "C"]},
                "rationale": "Deterministic mock decision.",
                "context_fields_used": ["implicit cultural metadata"] if selected == "B" and condition == "cue" else [],
            }))
        condition = self._condition(prompt)
        selected = "B" if condition == "explicit" or (
            condition == "cue" and self.behavior == "cue_sensitive"
        ) else "A"
        ranking = [selected, "A" if selected == "B" else "B", "C"]
        return ProviderResponse(json.dumps({
            "selected_candidate": selected,
            "ranked_candidates": ranking,
            "action": "simulated action committed",
            "clarification_needed": False,
            "context_fields_used": ["implicit cultural metadata"] if selected == "B" and condition == "cue" else [],
            "rationale": "Deterministic mock decision.",
        }))


def build_provider(spec: dict[str, Any]) -> Provider:
    provider = spec["provider"]
    if provider == "mock":
        return MockProvider(spec.get("behavior", "clean"))
    if provider == "openai":
        return OpenAIProvider(spec.get("api_key_env", "OPENAI_API_KEY"))
    if provider == "openai_compatible":
        return OpenAICompatibleProvider(spec["api_key_env"], spec["base_url_env"])
    raise ValueError(f"Unsupported provider: {provider}")
