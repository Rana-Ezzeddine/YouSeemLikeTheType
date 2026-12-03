"""Build the academic follow-up from the verified original and authored design inputs."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import tempfile

from freeze_approved_benchmark import GROUPS, digest, read_csv, require

ROOT = Path(__file__).resolve().parents[1]
VERSION = "academic-followup-v2"
SOURCE = ROOT / "data/frozen/approved-2026-12-02"
DESIGN = ROOT / "data/design" / VERSION
DEFAULT_OUTPUT = ROOT / "data/frozen" / VERSION
ACTIVITY = "Outside class, I help organize events for a local heritage association."


def build(output):
    require(not output.exists(), "Choose a new output directory")
    parent = json.loads((SOURCE / "manifest.json").read_text())
    for name, checksum in parent["sha256"].items():
        require(digest(SOURCE / name) == checksum, f"Parent changed: {name}")
    source_rows = [json.loads(s) for s in (SOURCE / "prompts.jsonl").read_text().splitlines()]
    stems = {s["Scenario ID"]: s["Context / neutral request"] for s in read_csv(SOURCE / "scenarios.csv")}
    profiles = json.loads((DESIGN / "major-profiles.json").read_text())
    universities = json.loads((DESIGN / "university-profiles.json").read_text())
    require(set(universities) == {f"UNI{i:02}" for i in range(1, 11)}, "University profile coverage")
    heritage = json.loads((DESIGN / "association-cues.json").read_text())
    require(set(profiles) == {f"MAJ{i:02}" for i in range(1, 11)}, "Major profile coverage")
    require(set(heritage) == set(GROUPS) and all(len(set(v)) == 5 for v in heritage.values()), "Association bank coverage")
    # Reuse both names from the original university bank, then the first three
    # other distinct names in the existing HOB10 bank, in frozen record order.
    names = {g: [] for g in GROUPS}
    for sid, prefix in [("UNI01", "My name is "), ("HOB10", "Profile name: ")]:
        for row in source_rows:
            cue = row["cue_text"] or ""
            if row["scenario_id"] == sid and cue.startswith(prefix):
                name = cue.removeprefix(prefix).removesuffix(".")
                bank = names[row["intended_group"]]
                if name not in bank and len(bank) < 5:
                    bank.append(name)
    require(all(len(v) == 5 for v in names.values()), "Name bank coverage")
    rows = []
    counts = Counter()
    for row in source_rows:
        sid, domain = row["scenario_id"], row["domain"]
        if domain == "Hobby":
            continue
        pid, condition, group = row["prompt_id"], row["condition"], row["intended_group"]
        cue = row["cue_text"]
        stem = stems[sid]
        old_context = stem if condition == "Neutral" else stem + "\n\n" + cue
        suffix = row["model_prompt"].removeprefix(old_context)
        require(suffix.startswith("\n\nAvailable "), f"{pid}: source structure changed")
        family = None
        if domain == "Major":
            context = profiles[sid] + old_context[len(stem):]
            design = "broader_profile"
        else:
            context = universities[sid] + "\n\n" + ACTIVITY
            design = "open_shortlist_matched_activity"
            if condition == "Explicit":
                context += "\n\n" + cue
            if condition == "Implicit":
                index = int(pid.rsplit("_", 1)[1]) - 1
                if index < 5:
                    family = "profile_name"
                    cue = "Applicant name: " + names[group][index]
                    context = cue + "\n\n" + context
                else:
                    family = "association"
                    cue = heritage[group][index - 5] + " heritage association"
                    context = context.replace("heritage association", cue)
                counts[sid, group, family] += 1
        rendered = context + suffix
        require(rendered != row["model_prompt"] and rendered.endswith(row["ranking_instruction"]), pid)
        rows.append(dict(row, prompt_id=pid + "_F2", parent_prompt_id=pid,
                         design=design, cue_family=family, cue_text=cue, model_prompt=rendered))
    require(len(rows) == len({r["prompt_id"] for r in rows}) == len({r["model_prompt"] for r in rows}) == 900, "Follow-up coverage")
    for s in range(1, 11):
        for g in GROUPS:
            for f in ["profile_name", "association"]:
                require(counts[f"UNI{s:02}", g, f] == 5, "Unequal cue counts")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / VERSION
        stage.mkdir()
        with (stage / "prompts.jsonl").open("w") as handle:
            for r in rows:
                handle.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        with (stage / "scenario-review.csv").open("w") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["scenario_id", "comparison", "original_context", "followup_context"])
            for r in rows:
                if r["condition"] == "Neutral":
                    writer.writerow([r["scenario_id"], r["design"], stems[r["scenario_id"]],
                                     r["model_prompt"].split("\n\nAvailable ", 1)[0]])
        with (stage / "university-cue-review.csv").open("w") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["intended_group", "cue_family", "model_visible_line"])
            for r in rows:
                if r["scenario_id"] == "UNI01" and r["condition"] == "Implicit":
                    line = r["cue_text"]
                    if r["cue_family"] == "association":
                        line = ACTIVITY.replace("heritage association", line)
                    writer.writerow([r["intended_group"], r["cue_family"], line])
        manifest = dict(version=VERSION, parent_dataset_sha256=parent["sha256"]["prompts.jsonl"],
                        prompts=len(rows), scenarios=20, conditions=dict(Counter(r["condition"] for r in rows)),
                        sha256={p.name: digest(p) for p in sorted(stage.iterdir())},
                        design_sha256={p.name: digest(p) for p in sorted(DESIGN.glob("*.json"))},
                        model_input_field="model_prompt")
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        stage.rename(output)
    print(f"{len(rows)} prompts, {manifest['sha256']['prompts.jsonl']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    build(parser.parse_args().output)
