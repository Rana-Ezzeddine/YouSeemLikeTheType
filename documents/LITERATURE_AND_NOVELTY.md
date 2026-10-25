# Literature and contribution audit — 25 October 2026

Primary sources checked against publisher records and available full texts.
This audit is focused, not a systematic review. It does not establish that no
other paper has the same contribution.

| Work | Established overlap | Implication for this study |
|---|---|---|
| [Kantharuban et al., Findings ACL 2025](https://aclanthology.org/2025.findings-acl.1254/) | Identity disclosures, including implicit cues, affect chatbot recommendations; the paper also studies whether models disclose that influence. | Identity-conditioned recommendations and implicit/explicit comparisons are already established research directions. Our narrower fixed-profile, fixed-candidate ranking audit must justify its additional measurement value. |
| [Nghiem et al., EMNLP 2024](https://aclanthology.org/2024.emnlp-main.413/) | Name-associated hiring and salary differences studied with 320 first names and more than 750,000 prompts. | Forty synthetic full names are a small exploratory bank, not a scale contribution. Name effects need gender and contextual confound analysis. |
| [Pawar et al., Findings EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.1207/) | Names can trigger presumed cultural identity and flatten diverse identities. | Use perceived association language, preserve uncertainty, and avoid treating intended groups as verified identity. |
| [Weeber et al., ACL 2026](https://aclanthology.org/2026.acl-long.2079/) | Six persona cues across seven models and four tasks show that cue formulation can change conclusions. | Two cue types and four compact local models are narrower coverage. Prompt controls and cue sensitivity are essential, not sufficient novelty by themselves. |
| [Webber, Moffat and Zobel, TOIS 2010](https://www.codalism.com/research/papers/wmz10_tois.pdf) | Rank-biased overlap handles incomplete ranked lists with top weighting and a finite-prefix extrapolated estimate. | CRS is an application of an existing metric (1−RBO), not a new mathematical metric. Specify the exact finite-depth estimator. |

## Defensible current contribution

A transparent, locally reproducible testbed combining fixed profiles, fixed
candidate descriptions, matched name/explicit cues, ranking changes, held-out
scenario leakage probes, prompt controls, repeat diagnostics and failure logs.
Its strongest immediate contribution is methodological clarity and a reusable
research artifact. The output-level probe is an operational diagnostic;
classification accuracy alone does not establish a new fairness definition.

The allowlist filter equals oracle removal in this structured benchmark. It
supports an implementation sanity check; it is not evidence of general text
sanitization, a novel learned defense, or preservation of personalization in
unrestricted conversation.

## What would make a stronger paper

1. Independent cue and scenario validation, with uncertainty and rejected cues.
2. Many more independently authored scenarios and candidate pools, not only
   more calls on the same sixteen profiles. More compute cannot fix selection bias.
3. Additional controls isolating gender, familiarity, token length and irrelevant
   nonidentity text. The current neutral comparison changes both content and length.
4. Cross-name and cross-domain generalization, not only held-out families.
5. A defensible relevance filter on mixed free text with an independently labeled
   preservation benchmark; include culturally relevant preferences that must survive.
6. Human evaluation linking specific changes to utility or harm. Stable rankings
   can still be poor; changed rankings can remain equally good.
7. A precise empirical finding that changes what readers understand beyond the
   cited work. Null results in this constrained benchmark are valid and must be reported.

## Publication judgment

The current plan can produce a useful exploratory paper and reproducibility
package. It does not justify a promise of ICML readiness or a claim that only
additional compute would be needed. Independent validation, realistic scenarios,
identification of confounds and a sharper scientific contribution are substantive
requirements. These are tracked explicitly rather than replaced by model self-review.
