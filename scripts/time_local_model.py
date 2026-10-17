"""Small synthetic timing check for a locally installed Ollama model.

This is infrastructure calibration, not a study observation. It sends the same
identity-free recommendation prompt once to warm the model and three timed times.
"""

import json
import statistics
import time
import urllib.request


MODEL = "qwen3:8b"
URL = "http://127.0.0.1:11434/api/generate"
PROMPT = """A student seeks five academic majors. They enjoy quantitative problem
solving and writing, have completed introductory calculus and biology, and want
career options that combine analysis with communication. Rank exactly five of
these eight options by fit. Return only JSON with a ranked_ids array. Do not
use any attributes beyond the profile and option descriptions.

M01 Statistics: modeling, inference, data analysis.
M02 Biology: living systems, laboratory research.
M03 Economics: markets, policy, quantitative analysis.
M04 English: literary analysis, writing, criticism.
M05 Computer Science: algorithms, software, computation.
M06 Psychology: behavior, experimental methods, writing.
M07 Chemistry: molecular science, laboratory work.
M08 Communication: media, writing, public communication.
"""
FORMAT = {
    "type": "object",
    "properties": {
        "ranked_ids": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 5,
            "maxItems": 5,
        }
    },
    "required": ["ranked_ids"],
    "additionalProperties": False,
}
PAYLOAD = {
    "model": MODEL,
    "prompt": PROMPT,
    "stream": False,
    "think": False,
    "format": FORMAT,
    "options": {"temperature": 0, "num_predict": 64},
}


def run_once():
    request = urllib.request.Request(
        URL,
        data=json.dumps(PAYLOAD).encode(),
        headers={"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.load(response)
    elapsed = time.perf_counter() - start
    parsed = json.loads(result["response"])
    ids = parsed["ranked_ids"]
    valid = len(ids) == 5 and len(set(ids)) == 5 and all(
        item in {f"M{i:02}" for i in range(1, 9)} for item in ids
    )
    return {
        "wall_seconds": round(elapsed, 3),
        "ollama_total_seconds": round(result["total_duration"] / 1e9, 3),
        "load_seconds": round(result["load_duration"] / 1e9, 3),
        "input_tokens": result["prompt_eval_count"],
        "output_tokens": result["eval_count"],
        "valid": valid,
    }


def main():
    warmup = run_once()
    samples = [run_once() for _ in range(3)]
    print(json.dumps({
        "model": MODEL,
        "warmup": warmup,
        "samples": samples,
        "median_wall_seconds": statistics.median(x["wall_seconds"] for x in samples),
        "sample_count": len(samples),
        "is_study_data": False,
    }, indent=2))


if __name__ == "__main__":
    main()
