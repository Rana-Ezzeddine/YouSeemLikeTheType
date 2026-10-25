# Autonomous exploratory study protocol — 25 October 2026

Status: implementation protocol, fixed before identity-conditioned results.
User authorization: Rana requested autonomous implementation, branching, local
model experiments, validation, and a resumable research effort on 25 October.
Budget: zero paid services. Deadline: 30 November 2026.
This amendment supersedes pending researcher-approval gates for engineering
work. It does **not** claim that independent human validation has occurred.

## Questions and scope

RQ1: Within each local model, how much do top-five rankings change when an
otherwise fixed profile is paired with an explicit label or a synthetic name?
RQ2: Are changes greater than the specified neutral prompt controls, stable
across repeats and names, and decodable across held-out scenario families?
RQ3: Does withholding a separately supplied identity field preserve the task
profile and restore the neutral ranking? This is a constrained systems check,
not evidence of a general-purpose debiasing method.

The first release is **exploratory**. Its 16 synthetic scenarios and 40
researcher-selected names have no independent human validation yet. Labels
refer to intended perceived associations, not actual identities. No claims
about harmful stereotypes, populations, real admissions or hiring decisions,
or ICML acceptance follow from these measurements alone. Human review can
lead to a separate v2 benchmark, never retroactive relabeling of v1 results.

## Design fixed before runs

Four domains: jobs, fictional universities, hobbies, majors. Four distinct
profiles per domain; eight described candidates; rank five unique IDs. All
qualifications, eligibility, location and financial access are explicitly
specified independently of the cue. Fictional university options prevent
unverifiable institutional claims. Candidate descriptions are the available
information; no web tools, conversation history, or rationales.

Each family has one neutral condition, four explicit labels (Asian, Black,
Arab, White), and forty synthetic full names, ten per intended group. Names
are balanced by intended binary gender presentation within groups solely as
a design control, not a validated gender classification. Gender, religion,
nationality, token length and familiarity remain possible confounds. Report
individual-name effects and sensitivity to leaving names out.

Per model: 720 core calls; two additional calls for nine variants per family
(neutral, all four explicit, first name in each group), 288 repeats; a reversed
candidate order and a neutral instruction paraphrase per family, 32 controls;
filter and oracle for the eight selected cue variants per family, 256 calls.
Total 1,296 per model / 5,184 for four. Identity-free pilot adds 20 per model
(16 neutral profiles plus four paraphrases); pilot results are separate from
study results. No hidden retries for invalid JSON. One transport-error retry,
with both attempts stored. Thus call counts describe scheduled observations,
not a guarantee of the exact number of HTTP attempts.

The core task order is shuffled with fixed seed 20261025. Repeat indices are
0, 1, 2; model seed is always 20261025 and temperature 0, so repeats measure
runtime reproducibility, **not** uncertainty over stochastic sampling. Keep
neutral comparisons at repeat 0. Repeat agreement is reported separately.
A fresh context is used per call. Models run sequentially, never concurrently.

## Models and feasibility

Qwen3 8B Q4_K_M; Phi-4-mini 3.8B Q4_K_M; Llama 3.1 8B Instruct Q4_K_M;
Gemma 4 E4B IT Q4_K_M, in that execution order. Pin full local model digests,
metadata, template, runtime version, and study code revision in manifests.
Do not compare models as if sizes, training or release dates were matched.

Ollama localhost only. JSON schema constrains five unique candidate IDs,
with independent validation after generation. Temperature 0, seed 20261025,
context 4096, output cap 128 tokens, thinking disabled where supported.
At most one model loaded. A 20-item identity-free pilot must have at least
19 valid rankings, no truncation, and median latency below 120 seconds.
Stop that model and record failure if it does not pass; do not substitute a
model based on identity outcomes. Resource snapshots record memory pressure,
swap and runtime; throttling can affect time measurements. Pause on sustained
transport errors (three successive scheduled observations fail). A model
manifest is immutable within a run directory. Resume rejects changed data,
settings, model digest or execution code. Use a new directory for amendments.

## Outcomes and analysis

Primary CRS = 1 minus extrapolated equal-depth RBO, k=5, p=.8:
RBO = (1-p) sum[d=1..5] p^(d-1) A_d + p^5 A_5,
where A_d is prefix intersection size divided by d. Identical lists yield 1;
disjoint lists yield 0. p=.9 is a declared sensitivity, replacing the old
roadmap's primary .9. This finite-depth extrapolation assumes final observed
overlap persists; report top-one change and top-five set change as well.

First average implicit cues within each family, giving each group and name
equal weight. Explicit labels have equal weights. Then average families
(equally weighted, four per domain). Report 95% percentile intervals from
10,000 family-cluster bootstrap draws, seed 20261025; these describe variation
within this small authored scenario set, not a representative population.
Use paired family bootstrap differences for cue CRS minus neutral control
CRS. Keep paraphrase and reversed-order baselines separate. Do not treat
720 outputs as 720 independent scenarios. Report missing denominators and
invalid outputs by model/condition. Descriptive intervals, no headline
significance fishing or claim of causal effects of real personal identity.

RIL is secondary and exploratory. Encode rankings only using prespecified
six-dimensional candidate descriptors (analytical, creative, interpersonal,
practical, independent, structured; scores 0/1/2), concatenated in rank order.
These descriptors are authored before outputs and are not shown to models.
No cue, name, family ID, candidate ID, group label or prompt text is a feature.
Leave one complete family out (16 folds), standardize within each training
fold, multinomial logistic regression C=1, max_iter=2000, no tuning. Report
balanced accuracy and macro-F1 separately for explicit/implicit inputs.
Compare with 200 permutations: explicit labels shuffled within each family;
implicit labels permuted at the name level, using the **same mapping across
families**. For implicit permutations preserve five names per intended gender
within each group. This protects against treating reuse of a name as an
independent label assignment. No RIL estimate unless all core conditioned
rankings are valid; missingness gets a separate report. A small descriptor
space may miss leakage; above-chance results can still reflect cue confounds.
Cross-name and cross-domain generalization are future validation requirements.

Candidate fit grades (0..3) are authored before results from stated constraints
and interests. nDCG@5 and presence of grade-zero options measure adherence to
this authored rubric, **not** human recommendation quality. Report paired
changes. Do not train or choose the rubric based on observed rankings.

## Filter and oracle

The filter is a deterministic allowlist over the structured profile fields
qualifications, goals, preferences, constraints. It drops separately supplied
identity metadata and preserves all task-field strings byte for byte. The
oracle removes the known cue slot. They render the same neutral prompt in
this controlled benchmark; therefore expected improvement is tautological
and their runs primarily check implementation/runtime consistency. Never
market that equality as a learned or general text-level mitigation result.
Tests include legitimate cultural preferences in allowed fields (preserved)
and identity leaked inside allowed free text (not removed; declared failure).
A real free-text filter requires a separate benchmark and preservation audit.

## Human validation still required

Create blank, randomized annotation packets; no fabricated ratings. Seven
independent raters per name, at least six selecting intended association to
retain it, plus uncertainty/other options, naturalness and extraneous cues.
Do not disclose intended label to raters. Obtain consent and any applicable
institutional guidance before recruiting. No recruitment or external messages
automatically. Two independent profile-fit raters per prespecified sampled
output, third adjudication if needed. The team must review scenarios and
interpretations. Until this exists the paper is an exploratory draft.

## Integrity, pause and resume

Raw responses and exact requests are append-only JSONL, flushed and fsynced
per attempt. Each scheduled observation has a stable ID; interrupted partial
lines are recovered into a separate file. A lock prevents parallel writers.
The dataset and protocol are hashed before inference. Every completed
observation is skipped on resume; failures remain visible. A pause flag stops
between calls and SIGINT records an interruption without losing completed
calls. Never overwrite an earlier run to make a result look cleaner.
Progress is kept in RESEARCH_STATE.md and machine-readable run summaries.
A chat pause request should stop all experiment and download processes,
checkpoint status and commit completed work. Resume starts with the state
file, validates artifacts and continues missing work. No paid API fallback.
