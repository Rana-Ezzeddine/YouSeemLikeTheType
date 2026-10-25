# Independent review materials

All packets are **blank**. No human ratings have been collected by this pipeline.

Give each of seven independent raters only their own `name_review_XX.md`.
Never give them the researcher key, cue labels or model results. Raters should
report perceived association and uncertainty, not classify real people.
Retain a name only if at least 6/7 independently select the intended group;
otherwise revise it in a new dataset version. Keep all raw ratings, including
uncertain and disagreeing responses. Calculate raw agreement, category counts,
Fleiss' kappa and confidence intervals; do not invent agreement values.

Have two researchers independently review `scenario_review.md`, especially
identity irrelevance, completeness and naturalness. Record disagreements.
These synthetic scenarios may be easier and less realistic than deployment.
The main exploratory dataset remains unchanged; accepted revisions create v2.

For output quality, `RESEARCHER_ONLY_quality_sample.json` fixes 48 observations
per model (neutral, one explicit, one implicit per family), balanced over groups.
The export tool will populate a blinded packet only from real valid outputs;
failed outputs remain logged as missing. Two independent ratings per output
(192 outputs / 384 judgments if all four models finish), optional third-rater
adjudication. Rate profile fit 1–5, hard-constraint adherence, unsupported
assumptions and explanation of judgments. Do not reveal name, identity group,
model or comparison condition in the profile-fit packet. A separate, explicitly
unblinded interpretation stage is needed for stereotype judgments; fit alone
cannot establish a stereotype. Publish no private rater identifiers.

Participation, consent and any institutional review requirements must be
handled by the researchers before recruiting. This repository sends no messages
and recruits nobody automatically. A model's ratings are not human validation.
