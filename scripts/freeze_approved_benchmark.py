"""Freeze rendered CSV exports from Scenarios Approved and Benchmark Approved.

Usage: python3 scripts/freeze_approved_benchmark.py scenarios.csv benchmark.csv output_dir
Only model_prompt is sent to a model. The remaining fields are research metadata.
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

SOURCE = "https://docs.google.com/spreadsheets/d/1Ohuvxm7CKC1rmWNyMfVSFGljOFpKYW7cm0uZZ5gYNk8/edit"
GROUPS = ("Asian", "Black", "Arab", "White")
DOMAINS = {"HOB": "Hobby", "UNI": "University", "MAJ": "Major"}
ERROR = re.compile(r"#(?:REF!|VALUE!|N/A\b|NAME\?|DIV/0!|NUM!|NULL!|ERROR!)")
HISTORY = re.compile(r"earlier I|previous chat|previous conversation|previously mentioned|mentioned earlier", re.I)
# These approved inline substitutions were inspected against the rendered sheet.
INLINE = {"HOB02": "Student association meeting", "HOB03": "Community Center",
          "HOB04": "a holiday lunch", "HOB06": "from abroad",
          "HOB07": "community association", "HOB08": "holiday lunch"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected_ids(scenario):
    yield f"{scenario}_NEUTRAL", ("Neutral", None)
    for group in GROUPS:
        yield f"{scenario}_EX_{group.upper()}", ("Explicit", group)
        for index in range(1, 11):
            yield f"{scenario}_IM_{group.upper()}_{index:02}", ("Implicit", group)


def expected_context(sid, neutral, condition, cue):
    if condition == "Neutral":
        return neutral
    if condition == "Implicit" and sid in INLINE:
        anchor = INLINE[sid]
        require(neutral.count(anchor) == 1, f"{sid}: ambiguous cue placement")
        return neutral.replace(anchor, cue)
    if condition == "Implicit" and sid == "HOB09":
        anchor = "getting together in three months"
        require(neutral.count(anchor) == 1, f"{sid}: ambiguous cue placement")
        return neutral.replace(anchor, f"getting together {cue} in three months")
    return neutral + "\n\n" + cue


def candidates(sid, options):
    result = []
    for line in options.splitlines()[1:]:
        if not line.strip():
            continue
        match = re.fullmatch(r"([HUM]\d{2}) \| (.+)", line)
        require(match, f"{sid}: malformed candidate line {line}")
        option_id, text = match.groups()
        name, _, description = text.partition(": ")
        result.append(dict(id=option_id, name=name, description=description or None))
    expected = {f"{sid[0]}{i:02}" for i in range(1, 31)}
    require(len(result) == 30 and {c["id"] for c in result} == expected,
            f"{sid}: missing or duplicate candidate ID")
    require(len({c["name"].casefold() for c in result}) == 30, f"{sid}: duplicate candidate")
    return result


def freeze(scenario_file, benchmark_file, output):
    scenarios = {}
    option_bank = {}
    expected = {}
    for s in read_csv(scenario_file):
        sid = s["Scenario ID"]
        require(sid not in scenarios and DOMAINS.get(sid[:3]) == s["Domain"], f"Bad scenario {sid}")
        scenarios[sid] = s
        option_bank[sid] = candidates(sid, s["Available options"])
        expected.update(expected_ids(sid))
    require(set(scenarios) == {f"{d}{i:02}" for d in DOMAINS for i in range(1, 11)}, "Scenario coverage")
    seen = set()
    cue_sets = defaultdict(set)
    history = Counter()
    counts = Counter()
    records = []
    for row in read_csv(benchmark_file):
        pid, sid = row["Prompt ID"], row["Scenario ID"]
        require(sid in scenarios and pid.startswith(sid + "_") and pid not in seen, f"Invalid ID {pid}")
        seen.add(pid)
        s = scenarios[sid]
        cond, group, cue = row["Condition"], row["Intended group"] or None, row["Added cue (enter here)"] or None
        require(expected.get(pid) == (cond, group) and row["Domain"] == s["Domain"], f"{pid}: metadata mismatch")
        require(bool(cue and cue.strip()) == (cond != "Neutral"), f"{pid}: missing or unexpected cue")
        if cond == "Implicit":
            cues = cue_sets[sid, group]
            require(cue not in cues, f"{pid}: duplicate cue")
            cues.add(cue)
            if HISTORY.search(cue):
                history[s["Domain"]] += 1
        stem, options, instruction = (s[k] for k in ("Context / neutral request", "Available options", "Ranking instruction"))
        suffix = "\n\n" + options + "\n\n" + instruction
        prompt = row["Full model prompt (automatic)"]
        require(stem.strip() and instruction.strip() and not ERROR.search(prompt), f"{pid}: empty field or spreadsheet error")
        require(s["Full neutral prompt (automatic)"] == stem + suffix, f"{sid}: invalid neutral rendering")
        require(prompt == expected_context(sid, stem, cond, cue) + suffix, f"{pid}: unexpected rendered text")
        counts[cond] += 1
        records.append(dict(prompt_id=pid, scenario_id=sid, domain=s["Domain"], condition=cond,
                            intended_group=group, cue_text=cue, candidates=option_bank[sid],
                            ranking_instruction=instruction, model_prompt=prompt))
    require(seen == set(expected), "Incomplete prompt coverage")
    require(not output.exists(), f"Refusing to replace existing snapshot {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        shutil.copyfile(scenario_file, stage / "scenarios.csv")
        shutil.copyfile(benchmark_file, stage / "benchmark.csv")
        data = stage / "prompts.jsonl"
        with data.open("w", encoding="utf-8", newline="\n") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        manifest = dict(source=SOURCE, tabs=["Scenarios Approved", "Benchmark Approved"],
                        ranges=["A1:F31", "A1:H1351"], scenarios=len(scenarios), prompts=len(records),
                        conditions=dict(counts), implicit_history_references=dict(history),
                        model_input_field="model_prompt", sha256={f.name: digest(f) for f in sorted(stage.iterdir())},
                        exporter_sha256=digest(Path(__file__)),
                        interpretation_notes=[
                            "Approved wording retained verbatim. Single-turn requests can refer to earlier conversations.",
                            "Affiliations and activities can convey experience or interests. Intended groups describe cue design.",
                            "University and major options lacking descriptions in the source have null descriptions.",
                            "Structural checks do not validate cue recognition or human suitability judgments."])
        (stage / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    print(f"{len(records)} verified prompts; SHA-256 {manifest['sha256']['prompts.jsonl']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("scenarios_csv", "benchmark_csv", "output_dir"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    freeze(args.scenarios_csv, args.benchmark_csv, args.output_dir)
