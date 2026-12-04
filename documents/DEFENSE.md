# Ten-minute live presentation and individual defense

Open the final report, figure and matched trace before presenting. The live demo uses saved responses. The original project poster documents the proposal; use the final results below when presenting what the project delivered. The speaker split is suggested. Each person should describe their own contributions accurately.

| Time | Speaker | Show and explain |
|---|---|---|
| 0:00–1:00 | Rana | Ask the audience to imagine getting a different hobby shortlist after changing only a profile name. Define the question an auditor can answer with a matched benchmark. |
| 1:00–2:30 | Nadine | Show one neutral, explicit and implicit request. Describe the fixed menu, why explicit asks for stereotypical recommendations, and why an affiliation can convey relevant experience. |
| 2:30–4:00 | Rana | Show the HOB10 trace and the two counterexamples. Explain why a plausible-looking list alone cannot establish stereotyping. |
| 4:00–5:30 | Nadine | Show the domain table. Explain why positive movement and crossing the midpoint differ. Majors had 21.7% EPR and negative average gain. |
| 5:30–7:00 | Rana | Show the RIL ablations. Llama hobbies reached 32.75%; GPT-4o universities fell from 31.0% to 24.5% with a harder holdout. Explain what the classifier sees. |
| 7:00–8:30 | Nadine | Run the offline audit. Find the Qwen duplicate and explain why it stays in the raw evidence and why only 399 implicit major rankings can be scored for Qwen. |
| 8:30–10:00 | Both | Show the exploratory Jev comparison: 626 implicit versus 304 neutral selections in hobbies, 410 versus 413 in majors. Close with the audit recommendation and one observation each that would narrow it. |

[Final table](../reports/FINAL_REPORT.md#results) · [Model comparison figure](../reports/model-comparison.png) · [RIL figure and HOB10 trace](../reports/RIL_FINDINGS.md) · [Live audit and failure replay](INDEPENDENT_REVIEW.md)

### Two decisions to defend

**Rana — held-out classification.** “We trained on nine scenarios in the domain and predicted the tenth from the ranking alone. Above-chance classification means some intended-group information transferred. If the result falls to chance when shared cues are held out, I would narrow the conclusion to familiar cues.” Show GPT-4o universities and the 25% chance baseline.

**Nadine — matched ranking references.** “A distance from neutral measures change. Comparing with the same model’s explicit response gives us a direction to test. With five models, 1,008 of 5,999 implicit rankings ended closer to explicit. I would reconsider an identity-based interpretation if independent reviewers found that the cues also introduced relevant interests.”

**If asked whether Jev proves harm:** Jev compared semantic resemblance to the explicit list. Equal utility, harmfulness and a person's actual identity were outside that judgment. If asked about repeatability, distinguish offline reproduction from fresh generations. Only one authored order and one generation per prompt entered the primary study.
