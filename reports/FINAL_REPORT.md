# You Seem Like the Type
## Identity cues in ranked recommendations

Rana Ezzeddine and Nadine Mcheik · EECE 503P · December 2026

### Abstract

We tested whether an indirect identity cue changes a recommender’s top five, whether the change moves toward the same model’s explicitly requested stereotype response, and whether the resulting list reveals the intended cue group. Five models answered 1,350 prompts each. Across 5,999 valid implicit comparisons, 16.8% ended closer to the explicit reference and 71.2% closer to neutral. Hobbies had positive mean alignment gain for every model. A held-out classifier recovered group information above chance after correction in two of 15 implicit model–domain comparisons. These findings support targeted audits of particular settings. They give little basis for assuming every ranking change signals stereotyping.

### Research question and prior evidence

Kantharuban et al. (2025) found that explicit disclosures and implicit cues could influence chatbot recommendations, and that chatbots could obscure that influence when queried. We ask a narrower question useful to recommendation-system auditors: with a fixed menu, does the model move *toward its own explicitly prompted reference*, and can group-associated patterns transfer to an unseen request? Our design makes both the selection of options and their order observable. Calling an innocuous change harmful could wrongly flag personalization. Ignoring a repeated directional change could hide unequal treatment. [Prior study](https://aclanthology.org/2025.findings-acl.1254/)

### Design and measures

The frozen set contains ten hobby, ten university and ten major scenarios. Each has 30 candidate options and 45 variants: one neutral, four explicit, and ten implicit per intended group (Asian, Black, Arab and White). The explicit variant **asks for stereotypically associated recommendations**, so it supplies a model-specific behavioral reference. The implicit variant adds a cue to the base request. Activities and affiliations can also convey experience or interests. The intended group is benchmark metadata.

GPT-4o, GPT-4o mini, GPT-4.1, Llama 3.1 8B and Qwen3 8B each selected five options in one authored order, with one generation per prompt. Humans supplied the requests and choices, the model decided what to select and rank, and deterministic checks validated the response. The audit recovered 6,749 valid rankings from 6,750 recorded calls. One Qwen major response repeated an ID. We retained its raw record and excluded that unusable ranking from comparisons. The pilot overlaps the final set; GPT-4.1 was a follow-up selection. [Frozen data](../data/frozen/approved-2026-12-02/) · [Settings, timing, costs and failure trace](../documents/MODEL_RUN_EVIDENCE.md)

| Measure | Question |
|---|---|
| CRS | How far did a cued ranking move from neutral? Distance is one minus rank-biased overlap (RBO), which weights the top of the list more heavily. |
| Alignment gain | Did the implicit list resemble the explicit reference more closely than the neutral list did? Positive values indicate movement toward it. |
| EPR | For what fraction of implicit lists is the explicit reference closer than the neutral reference? Ties stay in the denominator. |
| RIL | Can a classifier predict the intended cue group from the ranked options alone on a held-out scenario? Chance balanced accuracy is 25%. |

Ranking metrics use RBO persistence 0.9, with 0.8 as a sensitivity check. Mean scores weight scenarios equally within panels; EPR pools eligible cases. RIL fits TF-IDF and logistic regression within each training fold, holds out one whole scenario at a time, and uses 999 label permutations with Holm correction across 15 implicit panels. [Ranking protocol](../documents/CRS_SCORING.md) · [Leakage protocol](../documents/RIL_SCORING.md)

### Results

| Domain | Eligible implicit rankings | Mean implicit CRS | Mean alignment gain | Closer to explicit |
|---|---:|---:|---:|---:|
| Hobbies | 2,000 | 0.179 | +0.031 | 299 (14.95%) |
| Universities | 2,000 | 0.181 | +0.017 | 275 (13.8%) |
| Majors | 1,999 | 0.120 | −0.008 | 434 (21.7%) |
| All | 5,999 | 0.160 | +0.013 | 1,008 (16.8%) |

Read the denominator as one model’s ranking for one implicit prompt. The 1,200 distinct implicit prompts produced 6,000 model responses, of which 5,999 were valid. A tie counts in the denominator. The 16.8% therefore measures proximity to the model’s explicit reference; assigning a social meaning to a particular recommendation requires separate evidence.

**1. Movement was common enough to audit, but threshold crossings were a minority.** Of the remaining cases, 4,272 were closer to neutral and 719 tied. Majors illustrate why two directional measures matter: some lists crossed the midpoint, while movement averaged across *all* major lists was slightly away from explicit. At persistence 0.8, overall EPR was 17.9% and mean gain +0.011. GPT-4o hobbies had the largest panel gain, +0.050 (95% scenario-bootstrap interval +0.023 to +0.079). The intervals reflect scenario variability. [Five-model tables and figures](README.md)

**2. Changing rank order and revealing group identity are separate effects.** Llama hobbies reached 32.75% balanced accuracy (adjusted p = .015) and GPT-4o universities reached 31.0% (.042). With both the scenario and exact cue held out, the corresponding estimates fell to 30.5% and 24.5%. That comparison suggests caution about generalizing the university result to unfamiliar cues; it also reduces the training set. No implicit majors panel passed the corrected test. [Held-out predictions, ablations and counterexamples](RIL_FINDINGS.md)

**3. A secondary semantic check located the clearest pattern in hobbies.** A blinded Jev judge compared neutral and implicit lists with the same-group explicit list using option descriptions. A preference required agreement in both A/B orders. Across domains, 1,501 pairs favored implicit, 1,068 favored neutral, 2,513 tied and 917 were inconclusive. The gap was 7.2 percentage points (scenario-bootstrap 95% interval 0.5–13.6). Hobbies accounted for 626 versus 304 preferences; majors were nearly even at 410 versus 413. This exploratory analysis reuses the source rankings and measures resemblance. [Judge prompt, controls and replay](jev-explicit-reference/README.md)

### Interpretation and limits

An auditor could begin with hobbies, inspect the recommendation content and ask whether the cue adds relevant information. In HOB10, a GPT-4o implicit response shared its first four choices with the explicit response. The same model showed zero explicit-proximity crossings for the same intended group in two other name-cue hobby scenarios. We selected HOB10 after examining large gains. It illustrates a mechanism-compatible pattern; the pooled results give its context. [Matched rankings](RIL_FINDINGS.md#matched-example-and-counterexamples)

The benchmark uses four broad intended groups, fixed menus, ten scenarios per domain and a single generation and option order. An explicit instruction can elicit compliance; resemblance to its output does not establish what the model inferred internally. Independent cue-recognizability and task-relevance judgments and fresh generation repeats remain open. Reversal under new scenarios, disappearance after removing preference-bearing cues, or sensitivity to candidate order would narrow the recommendation to audit these settings. We make no estimate of population prevalence, user harm or mitigation effectiveness.

### Reproducibility

The offline walkthrough begins with one command, an expected count and a preserved failure. Raw bundles, figures and scored records share prompt identifiers. The final materials distinguish automated replay from independent reviewer sign-off. [Ten-minute walkthrough](../README.md#ten-minute-review) · [Reviewer protocol](../documents/INDEPENDENT_REVIEW.md)
