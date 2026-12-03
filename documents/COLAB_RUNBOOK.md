# Colab pilot runbook

Each researcher runs one model in a separate Colab runtime. Both notebooks use
the same frozen GitHub snapshot and write append-only checkpoints to their own
folder in the shared Google Drive directory `YouSeemLikeTheType`.


## Full runs in original option order

Open [the full-run notebook](../notebooks/run_full_ollama_colab.ipynb) in Colab once the pilot checks below are complete. Select your name in the assignment cell. Rana runs Llama and Nadine runs Qwen. Use separate GPU runtimes. Both runs use [the full configuration](../configs/full.json), [the frozen model assignments](../configs/full_models.json), and the same pinned runner and dataset revision. Each run uses one original ordering and one repetition.

Before inference, the notebook pulls the assigned model and requires its exact model digest and chat-template SHA-256 to match the frozen assignment. Its preflight must report 1,350 unique prompts with 30 neutral, 120 explicit, and 1,200 implicit prompts; 450 prompts in each domain; and 10 scenarios in each domain. Confirm the displayed model artifact, revision, and model-specific Drive folder under `YouSeemLikeTheType/runs/full/`. The two researchers must never share a run folder.

Resume a disconnected run only with the same notebook revision, assignment, model artifact, configuration, dataset, and folder. The final acceptance cell passes only when all 1,350 keys are recorded, the run is complete, status is `pass`, there are no unresolved provider errors, the model digest and template still match, and there are zero invalid answers. If invalid answers occur, keep the output folder unchanged and record the team's missing-data decision before scoring; do not silently replace them with fresh draws.

### Reading the completion checks

The runner summary reports `complete` for coverage of planned records. Its `pass` status requires completion, at least one valid ranking, and zero unresolved provider errors. The notebook also checks whether every ranking is valid. For Qwen, coverage was 1,350/1,350 and validity was 1,349/1,350. The stricter all-valid check therefore fails on the saved bundle. Preserve the duplicate-ID record and flag its affected comparison when scoring. The [evidence document](MODEL_RUN_EVIDENCE.md) links the record and the applicable missing-data rules.

## Fixed pilot settings

- Dataset: `approved-2026-12-02`
- Scenarios: `HOB01`, `UNI01`, `MAJ01`
- Per scenario: one neutral, four explicit, and one implicit cue per group
- Calls: 27 per model, 54 across both models
- Repetitions: 1
- Temperature: 0; seed: 42; candidate orderings: 1
- Network retries: 5; content retries: 0
- Structured response: five distinct scenario-specific IDs under
  `recommendations`
- Qwen thinking: disabled; the same `think=false` request is recorded for both
  models

## One-time setup

1. Open `notebooks/run_ollama_colab.ipynb` in Colab and choose a GPU runtime.
2. In Colab Secrets, add `GITHUB_TOKEN` with read access to the private repo.
3. Give the secret notebook access. Never paste the token into a notebook cell.
4. Set `RESEARCHER` and choose exactly one approved `MODEL_TAG`:
   `llama3.1:8b-instruct-q4_K_M` or `qwen3:8b`.
5. Set `DRIVE_OUTPUT_FOLDER` to the exact shared-Drive folder for that person,
   model and run version. Confirm it when the notebook asks. Never reuse a
   folder for another model, dataset, code revision or configuration.
6. Run all cells. The model download is about 5 GB and happens inside that
   temporary runtime.

Assignment for the pilot: Nadine runs `qwen3:8b`; Rana runs
`llama3.1:8b-instruct-q4_K_M`.

Results are stored at:

```text
MyDrive/YouSeemLikeTheType/runs/pilot/<researcher>/<model>/
  run_manifest.json
  model_metadata.json
  results/<one atomic JSON file per prompt>
  outputs.jsonl
  summary.json
```

`model_metadata.json` captures the exact local digest, Ollama version, model
details, generation parameters, capabilities, and the full chat template plus
its SHA-256 hash. `outputs.jsonl` is flushed to Drive after every call.

If Colab disconnects, reconnect, make the same selections, and run all cells
again. Completed valid or content-invalid calls are skipped. Provider failures
and an interrupted prompt are attempted again. If `run.lock` remains after a
hard disconnect, first verify that no other session is active, then set
`BREAK_EXISTING_LOCK = True` for one retry and immediately return it to
`False`.

Before any prompt is skipped, the runner compares the exact model tag and
digest, frozen dataset checksum, Ollama version, chat-template hash, source
revision, runner/configuration hashes, selected prompts and generation settings
against the saved manifest. A mismatch stops the run and requires a new folder.
The dataset checksum is also checked against the frozen repository manifest.
The configured 16,384-token context is checked against both the model limit and
a conservative bound for the longest selected prompt.

## Stop/go check before the main study

Both model folders must show 27 planned keys, at least one valid answer, no
unresolved provider errors, and an acceptable output-validity rate. Review runtime, truncation, invalid JSON,
duplicate IDs, and unknown IDs before changing any full-run setting. Freeze
those changes before viewing or comparing identity effects.
