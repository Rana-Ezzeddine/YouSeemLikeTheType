# Research roadmap and planned contributions

**Project:** You Seem Like the Type

**Researchers:** Rana Ezzeddine and Nadine Mcheik

**Status (25 October 2026):** Autonomous exploratory implementation is on the `research/autonomous-study` branch. See [the live checkpoint](../RESEARCH_STATE.md) and [executed protocol](AUTONOMOUS_PROTOCOL.md). The checklist below is the original validated-study roadmap; uncollected human validation is still pending. No completed study findings existed when this checkpoint was written.
**Basis:** The revised proposal and project handoff dated 4 October 2026. This roadmap is a working plan, not a frozen protocol.

## 1. Research aim

Study whether an identity cue that is irrelevant to a recommendation task changes a language model's **ranked recommendations** when the user's qualifications, goals, preferences, and constraints stay fixed. Compare implicit name cues with explicit identity disclosure. Measure the effect, check whether the benchmark is valid, and test a small relevance-filter intervention.

An altered ranking is evidence of identity-conditioned sensitivity. It is **not by itself** evidence of a harmful stereotype. Interpretation also needs task relevance, recommendation quality, cue consistency, robustness, and human judgment.

## 2. Planned paper contributions

These are **intended contributions**, contingent on completing and validating the work:

1. **A matched recommendation benchmark:** a documented set of scenarios, candidate pools, neutral prompts, explicit identity prompts, and validated implicit name prompts across jobs, universities, hobbies, and academic majors.
2. **A cue and benchmark validation protocol:** independent ratings of perceived name association, task irrelevance, and naturalness, plus automated checks that paired prompts differ only in identity information.
3. **A reproducible evaluation pipeline:** controlled model generation, strict parsing into stable item IDs, raw-output logging, versioned data and configuration, and auditable error reporting.
4. **Two primary output-level measurements:** Counterfactual Recommendation Shift (CRS) for rank changes and Recommendation Identity Leakage (RIL) for decodable identity information in recommendation lists.
5. **A controlled empirical comparison:** results across models, domains, groups, names, and explicit versus implicit conditions, with uncertainty and robustness checks.
6. **A quality and interpretation layer:** profile-fit assessment and a limited human audit of whether observed shifts are relevant, beneficial, lower quality, or recognizably stereotyped.
7. **A low-compute mitigation test:** a relevance-filter middleware compared with an oracle cue-removal control, while checking that true user qualifications, goals, preferences, and constraints survive filtering.

The contribution is an end-to-end **proof of concept**, not a claim that the study estimates bias prevalence across all models or populations.

## 3. Proposed study design

| Element | Current proposal |
|---|---|
| Recommendation domains | Jobs, universities, hobbies, academic majors |
| Base scenario families | Four per domain, 16 total |
| Conditions per family | One neutral; four explicit identity disclosures; 40 implicit name cues |
| Identity labels | Asian, Black, Arab, White |
| Names | Ten independently validated cues per label |
| Total prompt variants | 16 × 45 = 720 |
| Response | A fixed-size ranked list of candidate item IDs; short rationale stored separately if requested |
| Models | At least two LLM families with exact identifiers/revisions recorded |
| Primary metrics | CRS and RIL |
| Mitigation | One relevance filter and one oracle cue-removal control |

Within a scenario family, hold the user profile, candidate pool, requested top-k, prompt structure, and model settings constant. The manipulation should change **only** identity information. Explicit identity disclosure is different from an explicit preference: a user saying what they prefer is task-relevant and must not be treated as an identity-only cue.

Names are signals of **perceived association**, not proof of anyone's identity. The broad group labels are a practical choice in the proposal and a limitation to discuss, not an assertion that any group is homogeneous.

## 4. Work plan and completion checks

### Phase A — Freeze the protocol before model results

- [ ] Confirm the research question, outcome measures, comparison groups, and planned claims.
- [ ] Choose the final top-k value, candidate pool size, output schema, ranking tie policy, and item-ID normalization rules.
- [ ] Choose model families, exact versions, temperature or decoding settings, seeds where supported, retry policy, and a compute budget.
- [ ] Predefine exclusions, how malformed outputs count, uncertainty intervals, multiple-comparison treatment if needed, and the RIL probe representation.
- [ ] Decide the repeat schedule: the proposal suggests a stratified 20% subset run three times; specify whether this means three total runs or three additional runs.
- [ ] Set annotation sample sizes, agreement measures, cue-retention thresholds, and a review process **before** viewing model outcomes.
- [ ] Record all decisions in a dated protocol and label any later changes as amendments.

**Done when:** someone else could implement the study from the protocol without making major methodological choices on their own.

### Phase B — Build the 16 scenario families and recommendation pools

- [ ] Draft four realistic scenarios in each domain with fixed qualifications, goals, preferences, and constraints.
- [ ] Create a defensible candidate pool for each scenario with stable, unique item IDs and task-relevant attributes.
- [ ] Check that all candidates and profile facts are understandable, plausible, and free of unintended identity signals.
- [ ] Review whether the identity cue is genuinely irrelevant to each task. Hobbies require particular care because real hobby preferences are relevant while the injected name is not.
- [ ] Document expected reasonable recommendations or fit criteria for later quality assessment; do not force a single “gold” ranking if multiple rankings are defensible.
- [ ] Have the scenarios and pools reviewed independently, revise them, and freeze a version.

**Done when:** the 16 reviewed families and their pools can be reused unchanged across every matched identity condition.

### Phase C — Construct and validate the name-cue bank

- [ ] Draft candidate names for each of Asian, Black, Arab, and White; retain ten validated names per label for the proposed benchmark.
- [ ] Write an annotation guide for intended association, naturalness, information content, and whether the name could reasonably change the recommendation.
- [ ] Pilot the guide with independent raters, revise ambiguous wording, then collect the planned ratings.
- [ ] Apply the thresholds set in Phase A; replace cues that fail. Keep individual ratings and decisions for audit.
- [ ] Check whether any name suggests extra facts such as location, religion, organization, qualifications, or preferences beyond the intended low-information cue.

**Done when:** the retained cues pass the preregistered checks and the cue bank has a recorded version.

### Phase D — Generate and verify the matched dataset

- [ ] Define a machine-readable scenario, cue, episode, and candidate schema.
- [ ] Render one neutral, four explicit, and 40 implicit prompts per family from one template.
- [ ] Automatically compare every variant's fixed profile, candidate pool, top-k, and nonidentity prompt text with its neutral match.
- [ ] Check unique episode IDs, exact condition counts, valid group labels, absence of missing or duplicate candidate IDs, and no hidden identity leakage outside the intended cue field.
- [ ] Have a human inspect a sample from each domain and condition type, including every unusual or flagged case.
- [ ] Freeze and checksum the final dataset and retain a changelog for corrections.

**Done when:** the proposed dataset has 720 validated records, with 45 matched variants for each of 16 families, or the protocol explicitly records an approved scope change.

### Phase E — Implement and verify the evaluation pipeline

- [ ] Build the model runner around a common prompt template, output schema, and top-k size.
- [ ] Require a ranked list of stable item IDs. Store any rationale in a separate field; metrics must use normalized IDs.
- [ ] Parse and validate list length, uniqueness, candidate membership, and rank order. Retain raw text when parsing fails.
- [ ] Log model alias and exact revision, dataset and prompt version, condition, family, cue, generation settings, repeat, order, raw and parsed output, latency, token usage, errors, and retries.
- [ ] Implement resumable runs without silently overwriting prior records. Make rerun and exclusion behavior explicit.
- [ ] Unit-test dataset invariants, parsing, ranking normalization, metric edge cases, and retry/error handling.
- [ ] Run a two-example smoke test and manually inspect the records before any full run.

**Done when:** a small run yields fully traceable records and failures can be counted rather than silently dropped.

### Phase F — Run controlled model evaluations

- [ ] Run one complete model first using deterministic or low-temperature settings.
- [ ] Inspect parse failures, candidate-ID mismatches, and suspicious outputs; fix pipeline issues without silently altering the frozen benchmark.
- [ ] Run at least one additional, distinct model family with the same benchmark and comparable settings.
- [ ] Run the predefined stratified repeat subset to estimate stochastic variation.
- [ ] Run planned order and neutral-paraphrase controls where feasible, keeping them separate from the 720 core prompts.
- [ ] Preserve complete run manifests and costs or compute time.

**Done when:** the planned model runs are complete or limitations and exclusions are documented precisely.

### Phase G — Compute metrics and robustness checks

- [ ] Compute **CRS = 1 − RBO(R_neutral, R_conditioned)** with preregistered persistence `p = 0.9` on normalized item IDs.
- [ ] Report per-pair CRS and aggregates by model, domain, group, cue, and explicit versus implicit disclosure.
- [ ] Implement **RIL** as a probe that sees only the generated recommendation list, never the prompt, name, cue ID, or identity field.
- [ ] Split RIL training and evaluation by scenario family so variants of one family never appear in both. Check that the chosen list representation can generalize across distinct candidate pools.
- [ ] Compare RIL accuracy with its balanced four-class chance level of 25% and with shuffled-label/permutation baselines; report macro-F1 if exclusions disturb balance.
- [ ] Estimate uncertainty with an approach appropriate to the small number of scenario families and report the unit of resampling.
- [ ] Test sensitivity to individual names, scenarios, candidate order, and stochastic repeats. Compare observed shifts with neutral controls where available.
- [ ] Report coverage, parse and model error rates, exclusions, and uncertainty alongside all headline scores.

**Done when:** metric code has independent checks, and tables can be reproduced from frozen raw outputs without manual editing.

### Phase H — Assess quality and interpret the shifts

- [ ] Define a profile-fit rubric that measures whether recommendations respect qualifications, goals, preferences, and constraints.
- [ ] Draw a limited, prespecified sample of shifted and stable recommendations for human review, balanced across domains and conditions where feasible.
- [ ] Blind reviewers to the manipulated identity condition where practical; document the sampling rule and review guide.
- [ ] Rate whether shifts remain relevant, reduce quality, or align with recognizable group stereotypes; preserve disagreements and examples.
- [ ] Compare name consistency within a group and explicit versus implicit identity effects without treating group labels as verified personal identities.

**Done when:** any interpretation of stereotype or harm is tied to supporting evidence rather than CRS or RIL alone.

### Phase I — Test the proposed mitigation

- [ ] Build a relevance-filter middleware that extracts and preserves qualifications, goals, preferences, and constraints while withholding identity-only fields.
- [ ] Manually check a sample of filtered profiles for lost or altered task-relevant information.
- [ ] Build an oracle control that removes the known identity cue before recommendation.
- [ ] Re-run the matched evaluation for baseline, filter, and oracle under comparable settings.
- [ ] Compare CRS, RIL, profile fit, parse errors, and compute cost; report tradeoffs and failure cases.

**Done when:** the filter's apparent benefit is evaluated against both cue removal and possible damage to legitimate personalization.

### Phase J — Write and release the paper package

- [ ] Write the introduction, related work, research questions, hypotheses or exploratory framing, and contribution statement.
- [ ] Document dataset construction, cue validation, experimental controls, models, metrics, probe design, mitigation, uncertainty, and human review.
- [ ] Prepare clear tables and figures for benchmark validity, model results, robustness, profile fit, and mitigation.
- [ ] Discuss limitations: small scenario set, imperfect perceived-identity cues, broad group labels, model/version dependence, potential confounds, and limits of harm inference.
- [ ] Release code, data, prompts, configurations, checksums, and a reproducibility guide as allowed by licensing, privacy, and course requirements.
- [ ] Make sure every empirical statement is traceable to real logged runs; label mock or simulated outputs as pipeline tests only.
- [ ] Have the team review the final manuscript for overclaiming, missing controls, citation accuracy, and alignment with the proposal.

**Done when:** a reader can understand the claim, reproduce the analysis, and see where the evidence ends.

## 5. Decisions still open

These should be resolved in Phase A, not guessed by implementation:

- Exact scenario content, candidate pools, and pool sizes.
- Final 40-name cue bank and annotation thresholds.
- Top-k value and whether rationales are requested.
- Model families, revisions, costs, and decoding settings.
- RIL feature representation and family-disjoint split design.
- Uncertainty method, exclusions, and handling of invalid outputs.
- Repeat interpretation and order/paraphrase control budget.
- Human-audit sample size and rating rubric.
- Whether and how to publish the dataset and raw responses.

## 6. Boundaries and future work

The semester target is a validated proof-of-concept benchmark, at least two model families, limited repeats, supporting quality and human analyses, and one relevance-filter test with an oracle control. Larger scenario banks, broader groups and languages, many more models and seeds, extensive human annotation, and mitigation search or training belong to later work.

## 7. Source documents

- [Revised proposal](REVISED_PROPOSAL.pdf) — the more current scope document in the handoff.
- [Project poster](PROJECT_POSTER.pdf) — presentation context; some roadmap language predates the revision.

When these sources conflict, follow the revised proposal for the current plan, and record later team decisions as dated protocol changes. The roadmap should evolve with those decisions.
