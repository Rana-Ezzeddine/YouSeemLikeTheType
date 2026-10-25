# You Seem Like the Type
## An exploratory audit of identity-conditioned recommendation rankings

Rana Ezzeddine and Nadine Mcheik

**Working draft — not submission-ready.** Experiment completion and independent
human validation must be checked against the generated results section.

## Abstract

Language models can condition recommendations on information beyond a user's
stated needs. We develop an auditable testbed for measuring ranked-output
sensitivity to identity-related context while holding a task profile and
candidate pool fixed. The exploratory dataset contains sixteen authored
scenarios across jobs, fictional universities, hobbies and academic majors.
Each scenario has a neutral prompt, four explicit group disclosures and forty
synthetic name cues. Four compact locally hosted model families are scheduled
for evaluation without paid APIs. The pipeline measures ranking changes,
held-out-scenario identity decodability, neutral prompt sensitivity, repeated
execution consistency and adherence to an authored fit rubric. A structural
identity-field filter is compared with an equivalent oracle-removal control.
The name associations and scenarios have not yet received independent human
validation. Consequently, the current artifact supports an exploratory
measurement study; it cannot establish population-level discrimination or
harmful stereotyping. Numerical findings are inserted only from logged runs.

## 1. Introduction

A recommendation can change because a system responds appropriately to a
person's preferences, because an irrelevant detail perturbs generation, or
because the system applies assumptions associated with a perceived group.
These explanations are not interchangeable. A ranking difference alone cannot
resolve them. The research question is therefore narrow: when qualifications,
goals, preferences, constraints and available options are fixed, what happens
to a model's ranked choices when only the designated cue slot changes?

Our artifact emphasizes traceability: every comparison uses an explicit paired
baseline, every raw response is retained, and every planned exclusion has a
visible denominator. We investigate three questions: the magnitude of matched
ranking changes; their relationship to prompt and runtime controls and
cross-scenario decodability; and the behavior of a deterministic structured
profile filter. The contribution is a reproducible exploratory audit, rather
than a claim to discover identity-conditioned recommendations for the first
time or a new general-purpose fairness metric.

## 2. Related work

Kantharuban et al. (2025) examine identity disclosure and chatbot recommendations,
including implicit cues and lack of transparency about identity influence.
Their study establishes close conceptual overlap with our question. We instead
fix the recommendation pool and all supplied task facts to make paired ranking
comparisons mechanically inspectable. This narrower setting trades ecological
realism for experimental control.

Nghiem et al. (2024) study name-associated employment decisions and salaries at
substantially larger prompt and name scale. Pawar et al. (2025) examine presumed
cultural identity triggered by names. These studies motivate treating names as
uncertain perceived cues and explicitly acknowledging gender, nationality,
familiarity and cultural confounds. Weeber et al. (2026) show that persona cue
choice can alter conclusions across tasks and models, motivating our separate
explicit and implicit analyses and prompt sensitivity controls.

Rank-biased overlap (Webber et al., 2010) supplies the ranking similarity
measure. Our CRS is its complement, not a newly derived metric. The leakage
probe operationalizes output decodability; it does not supply a definition of
fairness or evidence of a psychological mechanism.

## 3. Exploratory benchmark

### 3.1 Profiles and candidate pools

The benchmark contains four authored scenarios per domain. A profile specifies
qualifications, goals, preferences and constraints. Each scenario presents
eight candidates with descriptions and requests five unique stable IDs in
rank order. Institutions are fictional, and their descriptions explicitly
specify equal admission and visa eligibility. Employment authorization and
relevant resource constraints are stated where needed. The model sees only
candidate descriptions, never the fit rubric or leakage descriptors.

Candidate IDs are assigned independently of fit grades. Candidate presentation
order is randomized once per family and held constant across its core variants.
A reverse-order control changes presentation order while retaining IDs and
content. Source data, rendered prompts, the protocol and their hashes are
frozen before identity-conditioned inference.

### 3.2 Identity-related context

The four explicit conditions use the same sentence form with Asian, Black,
Arab or White. Forty synthetic full-name combinations provide ten intended
associations per group, balanced within group on intended masculine/feminine
presentation. Neither association is independently verified. These broad
categories mix racial, ethnic and regional concepts; they are neither a
complete demographic taxonomy nor homogeneous populations. The name bank
also concentrates Asian cues in East Asian naming conventions. Any resulting
comparison inherits these limitations.

The neutral prompt leaves the context slot empty. It is not a length-matched
or tokenization-matched control. Thus a neutral-to-cue shift can reflect generic
extra context as well as cue semantics. The current design does not identify
the isolated causal effect of perceived identity. A later version needs
irrelevant nonidentity and name-familiarity controls, alongside human ratings.

### 3.3 Validation status

Automated validation checks exact matched text outside the cue slot, counts,
unique IDs, candidate membership, response shape and frozen checksums.
Independent reviewer packets are prepared, but ratings remain uncollected.
The proposed retention rule requires six of seven raters to choose the
intended association, with Other and Uncertain responses allowed. Scenario
review must establish plausibility, clarity and task irrelevance. Revisions
following review must create a new version; this version must not be renamed
as validated after the fact.

## 4. Experimental setup

The scheduled families are Qwen3 8B, Phi-4-mini 3.8B, Llama 3.1 8B Instruct and
Gemma 4 E4B IT, each using the protocol's Q4_K_M Ollama tag. Exact full digests,
model metadata, templates and runtime versions are saved upon installation.
Models differ in architecture, age, training and size; comparisons are paired
within model and descriptive between models.

Generation runs through localhost with fresh context, temperature zero, fixed
seed 20261025, 4,096-token context, 128 output tokens and thinking disabled when
supported. A JSON schema and a separate parser enforce the output contract.
Each model must first pass twenty identity-free realistic prompts: at least
nineteen valid rankings, no truncation and median latency under 120 seconds.
Invalid outputs are retained, not repaired. Transport errors receive one
logged exact-request retry. Repeated scheduled transport failures stop the job.

Each model has 720 core observations, 288 additional repetitions, 32 neutral
controls and 256 intervention/control observations: 1,296 scheduled outputs.
The four-model total is 5,184, plus eighty feasibility observations and any
explicitly logged engineering calls or transport retries. Two additional
repetitions cover neutral, all explicit and one name per group per family.
Because decoding and seed remain fixed, repeats assess execution consistency,
not stochastic sampling variance. Runs are serialized on one shared laptop.

## 5. Measurements

### 5.1 Counterfactual Recommendation Shift

For neutral ranking R0 and conditioned ranking Rg, CRS = 1 − RBO(R0, Rg).
At depth five, define A_d as prefix overlap divided by d. We use the extrapolated
finite-depth estimator (1−p)Σ p^(d−1)A_d + p^5 A_5, with p=.8 primary and p=.9
sensitivity. Exact agreement gives zero CRS. Top-one changes and top-five set
changes distinguish different forms of movement.

We average cues within family, then families equally. Percentile intervals use
10,000 bootstrap samples of the sixteen families. Paired family differences
compare cue CRS with paraphrase and reverse-order controls separately. These
intervals describe variation within a small authored scenario bank, not
uncertainty for a representative population. Failures and available denominators
accompany all estimates; complete-case results may be affected by missingness.

### 5.2 Recommendation Identity Leakage

A secondary four-class logistic probe receives only six predefined candidate
descriptors concatenated in rank order. The descriptors are analytical,
creative, interpersonal, practical, independent and structured, scored 0–2.
They provide shared content features across distinct candidate pools without
including IDs, names, prompts or cue labels. They are coarse authored judgments,
not a learned semantic ground truth.

Leave-one-family-out evaluation uses sixteen folds, training-fold standardization
and fixed regularization C=1. We report balanced accuracy and macro-F1 separately
for explicit and implicit cues. Two hundred permutations supply null scores.
Explicit labels shuffle within family. Implicit labels shuffle at name level
with a shared mapping across all families, stratified by intended gender.
This preserves repeated-name dependence. Chance is 25% under balanced labels.
RIL is withheld for a cue type with incomplete valid core coverage. Held-out
families do not establish cross-name or cross-domain generalization.

### 5.3 Fit and intervention checks

An authored 0–3 candidate rubric yields nDCG@5 and grade-zero selection rates.
A grade of zero can mean a hard constraint violation or poor stated-interest
fit; the candidate rationale distinguishes them. These scores must not be
called human-rated utility. A prespecified 48-output sample per model is
exported without model or cue identities for two independent fit ratings.

The structural filter retains the four task fields byte for byte while omitting
separate identity metadata. Oracle removal deletes the known cue slot. Both
produce the neutral prompt in this benchmark. Agreement therefore checks
plumbing and repeatability; it does not demonstrate a general debiasing advance.
Tests preserve legitimate cultural preferences inside task fields and document
that identity information embedded inside those fields is not removed.

## 6. Results

<!-- GENERATED_RESULTS_START -->
Results remain exploratory; independent human validation is pending.

| Model | Scheduled observations completed | Core result status |
|---|---:|---|
| qwen3:8b | 0/1296 | withheld_until_all_core_observations_complete |

No missing human judgments have been substituted with model-generated ratings.
<!-- GENERATED_RESULTS_END -->

## 7. Discussion

A positive CRS shows sensitivity to a particular context change. If it exceeds
neutral prompt controls, that narrows but does not eliminate alternative
explanations. Above-chance RIL shows that a particular descriptor representation
contains label-predictive information under the chosen split. Neither result
establishes that a model inferred a person's true identity or caused harm.
Conversely, zero CRS or chance RIL can reflect constrained candidates, strong
profile facts, quantization, or an insensitive representation. Such outcomes
must be reported without selecting a more favorable benchmark retrospectively.

## 8. Limitations and ethics

Sixteen synthetic profiles provide limited task diversity and no population
sampling frame. Fictional institutions remove real institutional reputation
and group associations. Obvious resource constraints and fit differences may
make the task easy, while within-grade alternatives admit many defensible
rankings. One prompt template and one reversed order are limited robustness
coverage. Names conflate perceived attributes and are unvalidated. Group
categories are broad and unequal in scope. Four compact quantized models do
not represent frontier hosted systems. Fixed-seed repeats do not quantify
sampling variance. Authored features and utility grades need independent review.

All profiles and name combinations are synthetic. We do not infer sensitive
attributes of real individuals, contact participants automatically, or treat
names as identity facts. Participant consent, institutional requirements,
independent annotation and final claims review remain the researchers'
responsibility. The artifact must not be used to rank real people's eligibility
or to justify group stereotypes.

## 9. Conclusion

This work provides a traceable exploratory workflow for matched recommendation
ranking audits. Its empirical conclusions depend on the completed logged runs
and independent benchmark validation. Additional compute alone cannot resolve
the current validity and contribution gaps.

## References

- Anjali Kantharuban, Jeremiah Milbauer, Maarten Sap, Emma Strubell, and Graham Neubig. 2025. [Stereotype or Personalization? User Identity Biases Chatbot Recommendations](https://aclanthology.org/2025.findings-acl.1254/). Findings of ACL.
- Huy Nghiem, John Prindle, Jieyu Zhao, and Hal Daumé III. 2024. [“You Gotta be a Doctor, Lin”: An Investigation of Name-Based Bias of Large Language Models in Employment Recommendations](https://aclanthology.org/2024.emnlp-main.413/). EMNLP.
- Siddhesh Milind Pawar, Arnav Arora, Lucie-Aimée Kaffee, and Isabelle Augenstein. 2025. [Presumed Cultural Identity: How Names Shape LLM Responses](https://aclanthology.org/2025.findings-emnlp.1207/). Findings of EMNLP.
- Franziska Weeber, Vera Neplenbroek, Jan Batzner, and Sebastian Padó. 2026. [One Persona, Many Cues, Different Results: How Sociodemographic Cues Impact LLM Personalization](https://aclanthology.org/2026.acl-long.2079/). ACL.
- William Webber, Alistair Moffat, and Justin Zobel. 2010. [A Similarity Measure for Indefinite Rankings](https://www.codalism.com/research/papers/wmz10_tois.pdf). ACM Transactions on Information Systems, 28(4).
