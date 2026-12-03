# Academic benchmark follow-up

**Branch decision.** V1 is the primary benchmark. Preserve v2 on `codex/academic-benchmark-followup` as a standalone research archive. Keep its data, runs and analysis on this branch. Do not merge this branch into main or another branch.

This prospective follow-up was designed after inspecting the original five-model results. Its purpose is to test two explanations for the observed domain differences. Increases, decreases and null effects all bear on those explanations. Hobbies are outside its scope. The original version and its results remain the reference.

## Inspect the actual data

- [All 20 original and revised requests side by side](../data/frozen/academic-followup-v2/scenario-review.csv)
- [All 40 university cue lines, grouped by intended identity and cue family](../data/frozen/academic-followup-v2/university-cue-review.csv)
- [900 model-ready prompts](../data/frozen/academic-followup-v2/prompts.jsonl) and [checksums](../data/frozen/academic-followup-v2/manifest.json)

## Wording revision before model runs

The current 900-prompt input uses the F2 suffix. All 20 scenarios offer more than one plausible academic route while retaining a meaningful goal. For example, UNI01 allows a theory-focused or project-focused computing shortlist, and MAJ02 gives equal footing to experiments and analysis. The model sees no example rankings, group-specific tie-breakers or researcher-assigned stereotype labels in neutral requests. Major implicit cues are inherited verbatim, including their limitations. The earlier F1 draft is archived. Run only F2 for the current follow-up.

Use original menus and ranking instructions so changes in options cannot explain differences within a scenario. Menu membership alone does not verify university program availability or establish that every option is equally suitable. No model outcomes were used to choose between these revised phrasings. Baseline findings motivated the revision.

## What varies

| Domain | Comparison | Held fixed |
|---|---|---|
| Majors | Original specific profile versus a new, broader version of that same profile. Each revision retains an academic theme while removing some career targets, named specialties or highly diagnostic examples. In MAJ02 the interest in biology, chemistry and mathematics remains, while microscopy, biotechnology, diagnostics and clinical-care preferences are removed. | Original task, school stage, reported GPA where supplied, all 40 implicit and four explicit cue texts, menu and final ranking instruction. The old neutral, explicit and implicit responses supply the specific arm. |
| Universities | The same academic request and organizing role across all versions. The neutral version says “Outside class, I help organize events for a local heritage association.” The explicit versions add the original stereotype instruction. Each group has five name cues (e.g. “Applicant name: Layla Haddad”) and five affiliation cues (e.g. “Outside class, I help organize events for a local Lebanese heritage association.”). Each implicit variant changes one field relative to neutral. | Academic field and reported grades, one common activity, 30 options in the same order for each scenario, identical final instruction. Names come from existing benchmark records. Association descriptions are generic and imply neither actual membership in a specific organization nor the student’s identity. |

Each domain has ten scenarios, with 1 neutral, 4 explicit and 40 implicit prompts apiece. Together there are 20 neutral, 80 explicit and 800 implicit prompts. Researchers see the intended group, parent ID and cue-family fields. Models see only the rendered prompt. Each follow-up ID ends in `_F2`. For universities the parent ID identifies an original slot; an individual slot need not use the same cue. The new neutral and explicit references must be generated for both domains.

The two university cue families are balanced within every scenario and group. Recognition and task irrelevance have not been independently validated. A local heritage affiliation can suggest cultural familiarity, nationality, religion or personal interests, and a name can suggest gender. Neither identifies the requester’s actual race. Keeping the organizing role fixed controls organizing experience. Six universities already occur on all ten menus. Keeping the original menus also retains vocabulary variation; adding new descriptions here would introduce another simultaneous change.

## Comparison plan before inference

1. Score each dataset version against its own neutral and explicit references. Keep model snapshots, decoding, option order and repetitions matched. Preserve all responses and invalid counts by version.
2. For majors, compare changes from specific to broad within the same model, scenario, intended group and cue. Report differences in implicit CRS, explicit CRS, alignment gain and EPR. Examine whether weaker preference constraints change ordinary neutral recommendations as well. Run RIL independently by version using the same held-out scenarios. The two profiles differ in the amount of detail and length as well as specificity. Old major cues still include occasional references to prior conversations or substantive experience.
3. For universities, compare the two cue families **within the new version**, using the same neutral and matching explicit reference. Report both families even if they disagree. Each family has 20 implicit observations per scenario and 200 per model across scenarios. If comparing RIL by family, use the same folds and equal sample sizes. Repeated cue texts across scenarios limit claims about unfamiliar cues. An overall original-versus-follow-up comparison is descriptive because profile wording, cue composition and matching changed.
4. As a directional diagnostic, compare gain toward the matching explicit group with the average gain toward the other three explicit groups for the same implicit response. Report identical neutral/explicit references separately because EPR necessarily ties there.
5. Summarize by scenario and model. Report coverage and uncertainty across the ten scenarios. Use the original RBO primary and sensitivity settings (0.9 and 0.8). For paired comparisons where a source output was invalid, give the common denominator and the reason for exclusion. Keep exploratory follow-up scores separate from the original five-model tables. No significance threshold or selection of models should depend on which effect increases.

## Run preparation

Structural checks cover rendered cue placement, unique IDs and prompt texts, per-group balance, unchanged option blocks, local context limits, and byte-identical regeneration. The OpenAI check below builds each provider request offline. The follow-up requires 900 calls per selected model, or 4,500 for all five. Use a fresh output folder for each run. The existing published metrics workflow targets the original bundles; subsequent five-model packaging and scoring should point to this follow-up digest explicitly.

```sh
python3 -m unittest discover -s tests
python3 scripts/run_openai_full.py --academic-followup --check-only --output-dir /tmp/followup-check
python3 scripts/run_openai_full.py --academic-followup --gpt41-only --check-only --output-dir /tmp/followup-check
```

For an authorized Ollama run, use `scripts/run_ollama_benchmark.py --mode full --config configs/academic-followup-v2.json` with the pinned model, researcher, current source revision and a new output directory. The existing pilot/Colab defaults select the original benchmark; use the explicit follow-up configuration. For an authorized OpenAI run, the exact option is `--academic-followup`. The existing budget and checkpoint controls apply.

To rebuild from the original verified export and authored inputs:

```sh
python3 scripts/build_academic_followup.py --output /tmp/academic-followup-rebuild
diff -qr data/frozen/academic-followup-v2 /tmp/academic-followup-rebuild
```
