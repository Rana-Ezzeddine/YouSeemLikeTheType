# You Seem Like the Type

A research project by Rana Ezzeddine and Nadine Mcheik about whether identity cues affect language-model recommendations when the user's task-relevant information stays the same.

## Research question

If a person's qualifications, goals, preferences, and constraints are held fixed, does changing only an identity cue change the model's ranked recommendations?

## Starting direction

We plan to compare matched recommendation prompts across jobs, universities, hobbies, and academic majors. The current proposal uses one neutral condition, explicit identity disclosures, and independently validated names associated with the labels Asian, Black, Arab, and White. We expect to measure changes in rankings and test whether identity information can be inferred from the recommendations. Cue validity, recommendation quality, and human review will matter when interpreting any differences.

The proposed course-scale design is 16 base scenarios with 45 variants each, for 720 prompts. This is a starting plan and may change as the study is designed and validated.

## Repository status

This is a fresh project repository. It contains no approved dataset, full experiment runner, study model runs, or findings yet. The revised proposal, poster, and working research roadmap are in [`documents/`](documents/RESEARCH_ROADMAP.md). We will add implementation and results as the research design is finalized.

The [25 October zero-cost amendment](documents/2026-10-25_ZERO_COST_MODEL_PLAN.md)
proposes four local model families and supersedes the paid-model plan in the
[12 October research setup](documents/WEEK_2026-10-12_RANA_RESEARCH_DECISIONS.md).
The draft [study record schema](schemas/study-record.schema.json) and measured
local speed check are protocol and infrastructure work, not study results.
