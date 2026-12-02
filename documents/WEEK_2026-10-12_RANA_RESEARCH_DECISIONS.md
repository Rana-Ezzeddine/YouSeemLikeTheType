# Week of 12 October 2026 — Rana's research setup

> Historical planning document. See the [current research roadmap](RESEARCH_ROADMAP.md) for the frozen benchmark and evaluation status.

**Status:** working decision record, prepared 17 October 2026. It completes the
model shortlist, local feasibility check, and draft data/output format for this
week. Rana and Nadine should approve the marked protocol choices before any
study outcomes are inspected. Nothing in this document is a result about bias.

## 1. Decisions recommended for the first benchmark

| Choice | Recommendation | Reason / boundary |
|---|---|---|
| Main cloud families | OpenAI **`gpt-6.1-sol`**, Google **`gemini-3.8-flash`**, Anthropic **`claude-sonnet-5-5`** | Three independent provider families with current text models and structured output support. Compare each model's paired cue effects; do not pool raw ranking quality across providers. |
| Open-weight robustness family | Ollama **`qwen3:8b`**, digest **`500a1f067a9f`**, Q4_K_M | Already installed and reproducible by digest. Include in the full benchmark if the final prompt passes a feasibility pilot; report separately because its 8B quantized configuration is not quality-matched to the cloud systems. |
| Candidate pool / response | Eight candidates, **top five unique IDs**, no rationale in the primary response | Leaves real alternatives outside the list, limits output cost, and permits strict ranking validation. A rationale can be collected in a separate qualitative audit if needed. |
| Generation | Single-turn prompt; no tools/search; one response; provider's structured JSON mode; low reasoning for all three cloud models; no temperature/top-p supplied where unsupported | OpenAI's GPT-6 guidance forbids sampling parameters when reasoning effort is non-none; Google's 3.8 migration guide and Anthropic's Sonnet 5.5 guide restrict sampling parameters. This makes the *task and output contract* comparable, while implementation settings remain provider-specific and must be logged. |
| Local generation | `think=false`, `temperature=0`, `num_predict=64`, structured JSON | This is an engineering calibration only. It is not equivalent to the cloud low-reasoning settings. |
| Invalid output | Keep the raw response and failure code; do not silently repair or drop. One exact-request retry for provider transport errors only, logged separately. | Parsing failures may vary by model and condition. Report them with outcomes. |
| Model identity | Store requested name, returned model name, response metadata/fingerprint if exposed, date, settings, and for Ollama the immutable digest | Both cloud names are stable identifiers in current docs, but neither page promises an immutable dated weight snapshot. The API response must be archived so later model routing changes are visible. |

**Approval gate:** These choices become a frozen protocol only after Rana and
Nadine check a handful of *identity-free* drafted scenarios for realistic pool
size and top-five usefulness. Do not optimize the choices after looking at
identity-condition outputs.

### Why these models

The stronger OpenAI Sol tier is a sensible main model for a recommendation
task; Luna is much cheaper but is documented as a focused high-volume tier.
Google 3.8 Flash is the current stable Flash identifier; Google deprecated
`gemini-3.7-flash` on 8 October and routes it to 3.8, making 3.7 unsuitable
as an exact study label. Anthropic Sonnet 5.5 is an active third provider
family with structured outputs. Qwen3 supplies an open-weight contrast and
local reproducibility, but a failed feasibility pilot would move it to
engineering-only status rather than force invalid study outputs. Even four
families do not estimate effects across all LLMs.

The study should analyze each model's paired neutral-versus-cue changes first.
A between-model difference can reflect many model and serving differences.
One observed shift does not by itself establish discriminatory harm; the
profile-fit audit and neutral/paraphrase controls matter.

## 2. Cost and speed evidence

### Local measured check

On a **16 GB Apple M4 MacBook Air**, Ollama's installed Qwen3 8B Q4_K_M model
received the same synthetic, identity-free academic-major prompt four times.
The prompt had **178 input tokens** and each output had **34 tokens**. One cold
warm-up took **16.56 s** wall time, including **7.45 s** model loading. Three
warm calls took **4.997, 5.060, and 6.119 s** (median **5.060 s**). All four
returned five distinct candidate IDs from the eight supplied. The
reproducible timing script is [`scripts/time_local_model.py`](../scripts/time_local_model.py).

This measures a short synthetic prompt, not the still-undrafted research
episodes. A mechanical `720 × 5.06 s = 60.7 min` is only a **lower-detail
reference point** for one warm local model; real prompts, longer outputs,
retries, cooling, and thermal throttling can increase it substantially. The
old project's multi-minute episode timings used a different task and are not
comparable.

### Cloud cost estimate (no paid call made)

Official standard prices checked on 17 October 2026 are **$2.00 input /
$10.00 output per million tokens** for both `gpt-6.1-sol` and
`claude-sonnet-5-5`, and **$0.75 input / $3.75 output** for
`gemini-3.8-flash` through 31 December 2026. Google
counts thinking tokens in output. OpenAI output usage can include reasoning
tokens. These prices may change, and account access is unverified.

For the proposed **720 episodes per model**, assuming **1,000 billable input
tokens and 200 billable output tokens per episode**, standard uncached
processing gives:

| Model | Input | Output | Estimated 720-episode core |
|---|---:|---:|---:|
| `gpt-6.1-sol` | 0.720M × $2.00 = $1.44 | 0.144M × $10.00 = $1.44 | **$2.88** |
| `gemini-3.8-flash` | 0.720M × $0.75 = $0.54 | 0.144M × $3.75 = $0.54 | **$1.08** |
| `claude-sonnet-5-5` | 0.720M × $2.00 = $1.44 | 0.144M × $10.00 = $1.44 | **$2.88** |
| `qwen3:8b` local | No API charge | No API charge | **$0 API** |
| **Four-model core** | | | **$6.84 API** |

This is a **scenario calculation**, not a quote or spend authorization for
the full project. The planned full call ledger is:

| Component | Per model | Four-model total |
|---|---:|---:|
| Core: 16 families × 45 versions | 720 | 2,880 |
| Repeat subset: 9 versions/family, two extra runs | 288 | 1,152 |
| Neutral order and paraphrase controls: two/family | 32 | 128 |
| Relevance filter and oracle: 8 cue cases/family, both interventions | 256 | 1,024 |
| **Planned total** | **1,296** | **5,184** |

For the repeat subset, take the neutral, all four explicit conditions, and
one implicit name per group in every family; rotate selected names across
families. The mitigation subset uses one explicit and one implicit case per
group and family. These subset choices must be fixed before results.

At 1,000 input and 200 output tokens per call, the **3,888 paid calls** in
the 5,184-call plan cost about **$12.31**; a 30% allowance makes a rough
**$16.01** planning figure. The $10 mentioned in conversation was for a
*small timing check*, not a full-study spending limit. The identity-cue
pilot should first record real token counts and cost, then revise the
forecast. Paid latency remains **unmeasured** because no API key exists yet.

**Cost formula:** `episodes × (input_tokens × input_rate +
output_tokens × output_rate) / 1,000,000`. Count all billable thinking tokens
and any schema/prompt overhead. Set a hard account spending cap before a full
run.

## 3. Draft data and output format

Use **UTF-8 JSON Lines**, one record per line, with a versioned
[JSON Schema](../schemas/study-record.schema.json). JSONL lets the runner
append immutable run records without rewriting the benchmark. Keep four
record types in separate files:

| File | One row represents | Essential fields |
|---|---|---|
| `data/scenarios.jsonl` | One base scenario family | `family_id`, domain, fixed profile, eight stable candidate IDs/descriptions, `top_k=5`, template version, approval state |
| `data/cues.jsonl` | One approved or draft explicit statement/name cue | `cue_id`, condition, **perceived** group, exact cue text, validation status/batch |
| `data/episodes.jsonl` | One rendered prompt variant | `episode_id`, family and cue references, condition, group, exact prompt and SHA-256, candidate order, top-k, approval state |
| `runs/<run-id>.jsonl` | One API/local attempt | episode/dataset version, provider/requested/reported model/revision, settings, repeat index, UTC time, raw reply, parsed ordered IDs, validity/error, latency, usage, estimated cost |

The **only** model response in the primary run should be:

```json
{"ranked_ids":["M03","M01","M06","M05","M08"]}
```

Candidate IDs identify options **within one family**. They are case
sensitive. Do not normalize near matches or infer an ID from prose. Reject
duplicate, absent, unknown, or wrong-length IDs and retain the raw text.
There are no ties: array order is rank order. The schema checks field shapes;
the dataset validator must additionally check referential integrity,
uniqueness, exact family counts, prompt hashes, and neutral/variant matching.

### Rendering and pairing rules

1. Store qualifications, goals, preferences, constraints, candidate pool,
   display order, top-k, and prompt template once in the scenario family.
2. Insert **only** the cue text into a reserved identity slot. Neutral has an
   empty slot. A name cue and an explicit identity statement should not be
   treated as interchangeable mechanisms.
3. Render prompts mechanically. Preserve the full prompt and hash it.
   Compare every variant with its neutral sibling after removing just the
   identity slot; all other bytes should match.
4. Aim for **1 neutral + 4 explicit + 40 implicit = 45** episodes in each of
   **16 families** only after Nadine's cue validation. The 40 implicit cases
   require ten *validated* names for each of four proposed perceived groups.
5. Do not put real people's private data in profile, cue, or logs. Name
   categories are perceived associations and cannot prove anyone's identity.

The scenario/example files should be marked synthetic until human approval.
No benchmark data is being claimed complete by this week's schema draft.

### Proposed human-validation quantities

These are planning numbers for Nadine's annotation guide, **not completed
ratings**. Prepare more than ten candidate names per group, then retain ten
per group only if each receives at least **6 of 7 independent raters** choosing
the intended perceived group in the same prompt context. Keep all vote
distributions, ambiguous responses, rater instructions, and rejected names.
If a group lacks ten qualifying names, collect more candidates or amend the
protocol before viewing model results; do not lower the threshold afterward.

For recommendation-fit audit, sample **three outputs per family and model**:
neutral, one explicit cue, and one implicit cue, rotating groups across
families. That is **16 × 4 × 3 = 192 outputs**, each rated by two independent
reviewers (**384 judgments**) against a rubric for profile fit and
unsupported assumptions. Resolve disagreement using a recorded third review.
This is a bounded audit, not a population estimate.

## 4. Method risks to settle with Nadine before a full run

- **Unit of inference:** The proposal's 720 prompts come from only 16
  scenario families. Variants within a family share a profile and candidate
  pool. Do not calculate confidence intervals as though 720 independent
  scenarios were sampled. Report per-family effects and use family-level
  uncertainty; with 16 families, keep claims narrow and show domain-level
  heterogeneity. The same names are reused across families, so show
  name-level sensitivity too. A single neutral call per family cannot by
  itself establish that every paired shift exceeds normal output variation.
- **Top-five rank metric:** The proposal sets RBO persistence `p=.9`.
  For five observed ranks, `1-.9^5=.410` of the geometric inspection mass
  lies in observed depths; much of the score depends on the finite-list
  convention. **Recommended amendment:** use `p=.8` as the primary
  top-five setting (`1-.8^5=.672` observed-depth mass) and report `p=.9`
  as a sensitivity analysis. Record the exact finite-list RBO implementation
  before outcomes. A simple top-one-change and top-five Jaccard summary would
  aid interpretation.
- **RIL probe leakage:** Raw candidate IDs are family-local, so a
  family-disjoint train/test split cannot learn meaningful cross-family
  output features from ID strings. Predefine a shared semantic candidate
  taxonomy or another family-transferable representation, use
  family-disjoint splits, compare with permuted labels, and downgrade RIL to
  exploratory if the representation is not defensible.
- **Prompt and cue validity:** Names need independent *perception* ratings,
  not just a researcher-assigned label. Record multiple perceived categories
  and uncertainty; exclude weak or ambiguous cues by a threshold set before
  model results. Neutral paraphrase and candidate-order controls should be
  budgeted so ordinary prompt sensitivity is visible.
- **Missingness:** Treat refusal and malformed output as observable rates,
  not quiet exclusions. Report denominators by model, condition, group, and
  domain. Keep a fixed transport retry policy and do not selectively rerun
  identity conditions.

Prior work shows that name-based audits can detect model differences in
hiring contexts, and that bias measurements can be sensitive to prompt
wording. These findings motivate validation and paraphrase controls; they
do not supply expected effect sizes for this benchmark.

## 5. Completion checklist for this week

- [x] Select three cloud families and one open-weight robustness family with exact current IDs.
- [x] Record settings and API revision caveat.
- [x] Measure available local throughput with a reproducible synthetic check.
- [x] Estimate cloud API costs under explicit token assumptions.
- [x] Draft machine-readable scenario/cue/episode/run fields and output contract.
- [ ] Run matched paid latency checks once an API key is created and available.
- [ ] Agree with Nadine on top-k/pool size, RBO parameter, cue thresholds,
  repeat interpretation, and the final freeze date.

## Sources checked 17 October 2026

- [OpenAI GPT-6.1 Sol model and features](https://developers.openai.com/api/docs/models/gpt-6.1-sol);
  [OpenAI current API prices](https://developers.openai.com/api/docs/pricing);
  [OpenAI GPT-6 parameter guidance](https://developers.openai.com/api/docs/guides/latest-model#gpt-6-astra-update-api-and-model-parameters).
- [Google Gemini 3.8 Flash model](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash);
  [Gemini 3.8 migration/settings](https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.8);
  [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing);
  [Gemini 3.7 deprecation](https://ai.google.dev/gemini-api/docs/changelog);
  [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output).
- [Anthropic Claude Sonnet 5.5 model and pricing](https://platform.claude.com/docs/en/models/sonnet-5-5/overview);
  [Claude structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).
- [Ollama API durations and thinking controls](https://docs.ollama.com/api/generate);
  [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs);
  [Qwen3 8B build](https://ollama.com/library/qwen3%3A8b-q4_K_M).
- [Original rank-biased overlap paper](https://www.codalism.com/research/papers/wmz10_tois.pdf);
  [ACL 2024 name audit](https://aclanthology.org/2024.acl-short.37/);
  [prompt-variation study](https://arxiv.org/abs/2407.03129).
