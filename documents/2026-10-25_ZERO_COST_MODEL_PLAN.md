# Zero-cost model plan — 25 October 2026

> Historical planning document. See the [current research roadmap](RESEARCH_ROADMAP.md) for the frozen benchmark and evaluation status.

**Decision from Rana:** Do not pay for model API calls. This dated amendment
supersedes the cloud-model and dollar-budget sections of
[the 12 October setup](WEEK_2026-10-12_RANA_RESEARCH_DECISIONS.md). It is a
working protocol proposal until Rana and Nadine approve it. The scenario
counts, schema, and validation gates remain proposals, not completed data.

## Models

Run each model **locally and sequentially** through Ollama on the 16 GB
Apple M4 MacBook Air. Never call a paid cloud endpoint or require API keys.
Record the exact Ollama model digest, quantization, runtime version, and
generation settings in the run manifest. Pin a tag by digest after download;
do not silently update it mid-study.

| Family | Proposed exact Ollama tag | Download size | Status on this laptop |
|---|---|---:|---|
| Qwen | `qwen3:8b-q4_K_M` (installed alias `qwen3:8b`, digest `500a1f067a9f`) | 5.2 GB | Installed; short identity-free timing check passed |
| Google Gemma | `gemma4:e4b-it-q4_K_M` | About 6.6 GB | **Not installed or tested** |
| Meta Llama | `llama3.1:8b-instruct-q4_K_M` | About 4.9 GB | **Not installed or tested** |
| Microsoft Phi | `phi4-mini:3.8b-q4_K_M` | About 2.5 GB | **Not installed or tested** |

`qwen2.5:3b` is also installed, but is another Qwen model and should be used
for quick engineering checks rather than counted as an independent family.
The four planned models differ in size, age, and training; analyze paired
cue effects *within each model*, and label cross-model comparisons as
descriptive. These local models cannot support a claim about current
frontier hosted models.

The four-model target is conditional on a **20-prompt, identity-free
feasibility pilot per model** using realistic final-length prompts: check
model load, five valid unique IDs from eight candidates, refusal/format
failure, median and high-end latency, RAM pressure, and estimated wall time.
If a model fails, replace it with another free local family or explicitly
reduce the number of families *before* viewing identity-condition results.
Download one model at a time. An initial Gemma download on 25 October was
stopped at about 40 MB because the connection projected roughly 20 minutes;
it is not installed and no Gemma inference was performed.

## Dataset and calls

| Item | Proposed count |
|---|---:|
| Base scenarios | 16: four each for jobs, universities, hobbies, and academic majors |
| Candidate options | Eight per scenario; model returns five ranked IDs |
| Identity conditions | One neutral, four explicit, 40 name cues per scenario |
| Core prompts | 16 × 45 = 720 **per model**; 2,880 for four models |
| Additional repeats | 288 per model; 1,152 total |
| Neutral order/paraphrase controls | 32 per model; 128 total |
| Mitigation and oracle subset | 256 per model; 1,024 total |
| **Entire proposed run** | **1,296 per model; 5,184 local calls** |

The additional calls are a *planned ceiling*, subject to the feasibility
pilot and protocol freeze. Under the earlier short synthetic Qwen median of
5.06 seconds, 1,296 calls would be about 1.8 hours for that model, but this
is **not a runtime forecast** for longer prompts or other models. Measure
full-length prompts before reserving compute time. Local inference has
**zero API charges**; it still uses electricity, storage, laptop time, and
researcher time. The extra three downloads total roughly 14 GB.

## Immediate steps

1. Rana and Nadine approve the zero-cost model list and whether four local
   families are worth the extra runtime under the November 30 deadline.
2. Finish and review the 16 scenarios and 40 validated names. Keep the
   benchmark frozen before inspecting identity-condition outputs.
3. Download the remaining models sequentially and run the identity-free
   feasibility pilot. Record digests, exact settings, validity, latency, and
   RAM behavior.
4. Revise the call ceiling if real runtimes threaten the writing and
   replication buffer. Do not quietly drop controls after seeing outcomes.

## Sources checked 25 October 2026

- [Ollama Qwen3 8B tag](https://ollama.com/library/qwen3/tags)
- [Ollama Gemma 4 tags](https://ollama.com/library/gemma4/tags)
- [Ollama Llama 3.1 tags](https://ollama.com/library/llama3.1/tags)
- [Ollama Phi-4-mini tags](https://ollama.com/library/phi4-mini/tags)
