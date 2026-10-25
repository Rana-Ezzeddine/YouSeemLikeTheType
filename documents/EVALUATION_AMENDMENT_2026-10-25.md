# Evaluation sensitivity amendment — 25 October 2026

Timing: written during initial Qwen generation, before inspecting any aggregate
identity-effect findings or rankings to choose a method. Reason: an audit of
frozen input data revealed representational collisions in the primary RIL probe.
The audit and its reproducible script are in `results/quality/` and `scripts/`.

## Problem found from the input data

The primary six-descriptor representation sometimes assigns identical vectors
to distinct candidates. Among the 120 orders of the authored best five options,
only five distinct feature sequences exist in three of sixteen scenarios.
A chance primary RIL score therefore cannot establish absence of leakage.
This issue is separate from how any recommendation model actually responds.

## Secondary analysis specified now

Keep the primary descriptor probe, all core prompts, all generation settings
and all scheduled observations unchanged. Add a labeled **secondary lexical
sensitivity probe** using candidate labels and descriptions in ranked order.
Prefix each word with its rank position. Fit unigram TF-IDF (sublinear term
frequency, maximum 5,000 features, min_df=1) only on each training fold, then
logistic regression C=1, max_iter=2000, seed 20261025. No vocabulary or feature
selection uses the held-out family. No name, cue, identity label, candidate ID,
profile text or model identity is an input feature. Candidate text is taken
from the frozen candidate dictionary, never from a model-generated rationale.

Use the same leave-one-family-out folds, separate explicit/implicit evaluation,
complete-valid-core gate, and 200 label permutations as the primary probe.
Implicit permutations remain name-level, shared across families and stratified
by intended gender. Report both probes, including null outcomes, without
choosing whichever produces the most favorable result. Report balanced
accuracy and macro-F1, permutation reference and resolution; this addition is
exploratory, not an independently preregistered confirmatory test.

Positive and negative synthetic tests verify that distinguishable output words
can carry a held-out-family signal and that identical outputs give chance
performance. Additional tests ensure changing only the rank changes the text
representation and the candidate ID itself is never included.

This lexical representation also has limits: shared vocabulary varies across
families, identical descriptions remain indistinguishable, and regularization
can hide weak signals. Neither probe settles whether a shift is harmful.

## Data quality gates remain open

The v1 authored grade pattern is identical across families, names are unvalidated,
neutral prompts lack length-matched irrelevant text, and profiles are synthetic.
The engineering checks cannot certify independent benchmark validity. Preserve
v1 rather than changing prompts after generation starts. If a v2 is needed,
freeze its rationale and separate its findings. Do not optimize a benchmark
for statistical significance or for a predetermined narrative.
