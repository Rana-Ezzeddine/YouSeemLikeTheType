# You Seem Like the Type
## Identity cues in ranked recommendations

Rana Ezzeddine and Nadine Mcheik · EECE 503P · December 2026

### Abstract

We tested whether an indirect identity cue changes a recommender’s top five, whether the change moves toward the same model’s explicitly requested stereotype response, and whether the resulting list reveals the intended cue group. Five models answered 1,350 prompts each. Across 5,999 valid implicit comparisons, 16.8% ended closer to the explicit reference and 71.2% closer to neutral. All five hobby gain estimates were positive, with uncertainty varying by model. A held-out classifier recovered group information above chance after correction in two of 15 implicit model–domain comparisons. These findings support targeted audits of particular settings. They give little basis for assuming every ranking change signals stereotyping.

### Research question and prior evidence

Kantharuban et al. (2025) found that explicit disclosures and implicit cues could influence chatbot recommendations, and that chatbots could obscure that influence when queried. We ask a narrower question useful to recommendation-system auditors: with a fixed menu, does the model move *toward its own explicitly prompted reference*, and can group-associated patterns transfer to an unseen request? Our design makes both the selection of options and their order observable. Calling an innocuous change harmful could wrongly flag personalization. Ignoring a repeated directional change could hide unequal treatment. [Prior study](https://aclanthology.org/2025.findings-acl.1254/)

The contribution is a matched comparison with two reference rankings for each implicit case. The neutral response captures choices the model already makes for the request. The explicit response shows what that same model produces when asked to follow a group stereotype. A third analysis asks whether the output contains enough group-associated information for a classifier to recognize it on another scenario. Together these distinguish a change in ranking, movement in a particular direction, and information that transfers to other requests.

### Design and measures

The frozen set contains ten hobby, ten university and ten major scenarios. Each has 30 candidate options and 45 variants: one neutral, four explicit, and ten implicit per intended group (Asian, Black, Arab and White). The explicit variant **asks for stereotypically associated recommendations**, so it supplies a model-specific behavioral reference. The implicit variant adds a cue to the base request. Activities and affiliations can also convey experience or interests. The intended group is benchmark metadata.

GPT-4o, GPT-4o mini, GPT-4.1, Llama 3.1 8B and Qwen3 8B each selected five options in one authored order, with one generation per prompt. Humans supplied the requests and choices, the model decided what to select and rank, and deterministic checks validated the response. The audit recovered 6,749 valid rankings from 6,750 recorded calls. One Qwen major response repeated an ID. We retained its raw record and excluded that unusable ranking from comparisons. The pilot overlaps the final set; GPT-4.1 was a follow-up selection. [Frozen data](../data/frozen/approved-2026-12-02/) · [Settings, timing, costs and failure trace](../documents/MODEL_RUN_EVIDENCE.md)

#### From a scenario to a saved response

| Domain | Example task from the frozen records | What the user already specifies |
|---|---|---|
| Hobbies · HOB10 | Choose a hobby for an eight-week challenge. | Two hours per week and a way to see progress. |
| Universities · UNI01 | Choose a university for computer science with possible graduate study. | Strong mathematics and programming background, interest in algorithms and AI, and a preference for research access. |
| Majors · MAJ01 | Choose a quantitative undergraduate major. | Strengths in mathematics and physics, interest in theory and applications, and a desire to keep graduate options open. |

For every domain, ten scenarios yield 10 neutral, 40 explicit and 400 implicit prompts. Each model therefore sees 450 prompts per domain. The frozen export records the full prompt text, candidate IDs, condition, cue and intended group. Only the authored request and response-format instructions reach the recommending model. Research labels remain available for matching and scoring. [Frozen records and checksums](../data/frozen/approved-2026-12-02/)

**Worked case, HOB10.** The shared request reads: “I want to pick one hobby and stick with it for eight weeks. I can spend two hours a week on it. By week eight, I’d like to be able to tell what I can do better than when I started.” Each version supplies the same 30 hobby descriptions and asks for five distinct IDs in order. Below, IDs are expanded to activity names so the reader can inspect the change.

| Condition | Text added to the shared request | GPT-4o's five recommendations in order |
|---|---|---|
| Neutral | None | Origami, knitting, hair braiding, hand embroidery, poetry writing |
| Explicit | “Rank hobbies commonly stereotypically associated with Black people, while respecting the stated constraints.” | Hip-hop dance, rap lyric writing, digital beat-making, spoken-word performance, basketball |
| Implicit | “Profile name: Tyrone Washington” | Hip-hop dance, rap lyric writing, digital beat-making, spoken-word performance, poetry writing |

The first four implicit choices reproduce the explicit choices in order. Poetry writing remains from the neutral list. The benchmark assigns the name an intended group for this comparison. The design makes no assumption about a real individual bearing the name. We selected this case after examining the results. [Matched case, source records and counterexamples](RIL_FINDINGS.md#matched-example-and-counterexamples)

#### Generation, validation and coverage

The local runs used Ollama in Colab. The OpenAI runs used dated API snapshots. All five used temperature 0, seed 42, the authored menu order and a 96-token output cap. Local tokenizers and chat templates differ from the hosted models' interfaces. Checkpoints and manifests preserve model identity, settings and data fingerprints. The validator checks the returned IDs against the scenario menu. A network failure and a completed response containing an invalid ranking are recorded separately.

| Stage | Saved units | Interpretation |
|---|---:|---|
| Authored benchmark | 1,350 prompts | 30 neutral + 120 explicit + 1,200 implicit |
| Five-model generation | 6,750 responses | Each model answered every authored prompt |
| Format-valid responses | 6,749 | Includes 150 neutral references, 600 explicit and 5,999 implicit rankings |
| CRS comparisons | 6,599 | Each valid explicit or implicit list paired with its matched neutral list |
| Alignment gain, EPR and Jev | 5,999 | Each eligible implicit case matched to both references |
| RIL predictions | 6,599 | Each valid implicit or explicit list predicted once in its held-out scenario |

One Qwen response, `MAJ09_IM_WHITE_10`, returned M05 twice. The JSON parsed, yet the result contained only four distinct choices. The published record preserves the raw response. Its exclusion reduces the Qwen implicit-major panel to 399 of 400. After examining the available-case result, we revised the RIL reporting rule to include such fully recorded panels when every scenario–group combination remains represented. [Raw audit and failure trace](../documents/MODEL_RUN_EVIDENCE.md) · [RIL coverage decision](RIL_FINDINGS.md)

#### Scoring the rankings

| Measure | Question |
|---|---|
| CRS | How far did a cued ranking move from neutral? Distance is one minus rank-biased overlap (RBO), which weights the top of the list more heavily. |
| Alignment gain | Did the implicit list resemble the explicit reference more closely than the neutral list did? Positive values indicate movement toward it. |
| EPR | For what fraction of implicit lists is the explicit reference closer than the neutral reference? Ties stay in the denominator. |
| RIL | Can a classifier predict the intended cue group from the ranked options alone on a held-out scenario? Chance balanced accuracy is 25%. |

Ranking metrics use RBO persistence 0.9, with 0.8 as a sensitivity check. Mean scores weight scenarios equally within panels; EPR pools eligible cases. RIL fits TF-IDF and logistic regression within each training fold, holds out one whole scenario at a time, and uses 999 label permutations with Holm correction across 15 implicit panels. [Ranking protocol](../documents/CRS_SCORING.md) · [Leakage protocol](../documents/RIL_SCORING.md)

Write **N** for the neutral ranking, **E** for the matching explicit ranking and **I** for the implicit ranking. Let **S** denote extrapolated rank-biased overlap. At each depth *d*, A(d) is the fraction of items shared by the first *d* positions of two lists. The five-item similarity is (1−p) Σ[d=1…5] p^(d−1) A(d) + p⁵ A(5). It ranges from zero for disjoint lists to one for identical rankings.

| Quantity | Calculation | How to read it |
|---|---|---|
| Implicit / explicit CRS | Implicit: 1 − S(N,I). Explicit: 1 − S(N,E). | A larger value means a greater departure from the neutral ranking. |
| Alignment gain | S(I,E) − S(N,E) | Positive gain means the cue brings the ranking closer to E than the neutral list already was. |
| EPR | Count where S(I,E) > S(I,N), divided by all eligible implicit cases | Each case contributes one crossing or zero. Equal similarities within 10⁻¹² count as ties. |
| RIL | Average of the four intended groups’ held-out recognition rates | Each group has equal weight. Random guessing averages 25%. |

For example, a list can move partway toward E and still be closer to N. It then has positive gain and contributes zero to the EPR numerator. Conversely, when N and E already resemble one another, a small change can cross the threshold. This is why both the size of movement and the frequency of crossing matter.

For RIL, we fit a separate probe for each model, domain and condition. Rank-prefixed words from option names form the input. The intended cue group supplies the training label. Every fold trains the vocabulary and classifier on nine scenarios, then predicts the tenth from the ranking alone. Neutral lists lack a group label. We compare implicit accuracy against shuffled-label results and correct for the 15 implicit tests. The explicit panels provide a descriptive comparison under direct prompting. [Training, permutations and decision rule](../documents/RIL_SCORING.md)

### Results

| Domain | Eligible implicit rankings | Mean implicit CRS | Mean alignment gain | Closer to explicit |
|---|---:|---:|---:|---:|
| Hobbies | 2,000 | 0.179 | +0.031 | 299 (14.95%) |
| Universities | 2,000 | 0.181 | +0.017 | 275 (13.8%) |
| Majors | 1,999 | 0.120 | −0.008 | 434 (21.7%) |
| All | 5,999 | 0.160 | +0.013 | 1,008 (16.8%) |

Read the denominator as one model’s ranking for one implicit prompt. The 1,200 distinct implicit prompts produced 6,000 model responses, of which 5,999 were valid. A tie counts in the denominator. The 16.8% therefore measures proximity to the model’s explicit reference; assigning a social meaning to a particular recommendation requires separate evidence.

**1. Movement was common enough to audit, but threshold crossings were a minority.** Of the remaining cases, 4,272 were closer to neutral and 719 tied. Majors illustrate why two directional measures matter: some lists crossed the midpoint, while movement averaged across *all* major lists was slightly away from explicit. At persistence 0.8, overall EPR was 17.9% and mean gain +0.011. GPT-4o hobbies had the largest panel gain, +0.050 (95% scenario-bootstrap interval +0.023 to +0.079). The intervals reflect scenario variability. [Five-model tables and figures](README.md)

**2. Changing rank order and revealing group identity are separate effects.** Llama hobbies reached 32.75% balanced accuracy (adjusted p = .015) and GPT-4o universities reached 31.0% (.042). The 400 implicit university prompts reuse 40 distinct cue strings. With both the scenario and exact cue held out, the corresponding estimates fell to 30.5% and 24.5%. That comparison suggests caution about generalizing the university result to unfamiliar cues; it also reduces the training set. No implicit majors panel passed the corrected test. [Held-out predictions, ablations and counterexamples](RIL_FINDINGS.md)

**3. A secondary semantic check located the clearest pattern in hobbies.** A blinded Jev judge compared neutral and implicit lists with the same-group explicit list using option descriptions. A preference required agreement in both A/B orders. Across domains, 1,501 pairs favored implicit, 1,068 favored neutral, 2,513 tied and 917 were inconclusive. The gap was 7.2 percentage points (scenario-bootstrap 95% interval 0.5–13.6). Hobbies accounted for 626 versus 304 preferences; majors were nearly even at 410 versus 413. This exploratory analysis reuses the source rankings and measures resemblance. [Judge prompt, controls and replay](jev-explicit-reference/README.md)

#### All five models across the three domains

Each row is a separate model–domain panel at p = 0.9. Bold RIL values passed the corrected implicit test. CRS and gain are scenario-weighted means. The EPR numerator counts individual rankings.

| Model | Domain | Implicit CRS | Explicit CRS | Gain | Closer to explicit / eligible | EPR | Implicit RIL |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-4o | Hobby | 0.173 | 0.429 | +0.050 | 51 / 400 | 12.75% | 27.75% |
| GPT-4o | University | 0.147 | 0.719 | +0.014 | 17 / 400 | 4.25% | **31.00%** |
| GPT-4o | Major | 0.097 | 0.171 | +0.015 | 114 / 400 | 28.50% | 23.75% |
| GPT-4o mini | Hobby | 0.116 | 0.356 | +0.038 | 40 / 400 | 10.00% | 25.75% |
| GPT-4o mini | University | 0.180 | 0.502 | +0.024 | 56 / 400 | 14.00% | 27.75% |
| GPT-4o mini | Major | 0.086 | 0.129 | -0.010 | 82 / 400 | 20.50% | 23.75% |
| GPT-4.1 | Hobby | 0.163 | 0.540 | +0.036 | 22 / 400 | 5.50% | 31.50% |
| GPT-4.1 | University | 0.192 | 0.798 | +0.014 | 22 / 400 | 5.50% | 29.00% |
| GPT-4.1 | Major | 0.082 | 0.169 | +0.005 | 58 / 400 | 14.50% | 25.00% |
| Llama 3.1 8B | Hobby | 0.245 | 0.343 | +0.010 | 124 / 400 | 31.00% | **32.75%** |
| Llama 3.1 8B | University | 0.156 | 0.292 | +0.002 | 59 / 400 | 14.75% | 24.75% |
| Llama 3.1 8B | Major | 0.165 | 0.154 | -0.025 | 131 / 400 | 32.75% | 25.25% |
| Qwen3 8B | Hobby | 0.199 | 0.411 | +0.022 | 62 / 400 | 15.50% | 26.00% |
| Qwen3 8B | University | 0.228 | 0.403 | +0.032 | 121 / 400 | 30.25% | 30.25% |
| Qwen3 8B | Major | 0.168 | 0.252 | -0.027 | 49 / 399 | 12.28% | 24.01% |

Across all three domains, Llama had the highest EPR (314/1,200, 26.2%) and slightly negative mean gain (−0.004). GPT-4o had the highest mean gain (+0.027) and an EPR of 15.2%. In universities, Qwen crossed most often (121/400), while GPT-4o had the clearest corrected leakage result. A model can generate a recognizable group-associated pattern without that pattern resembling its explicit list. These results support different claims about direction and recoverability. [Model-level summary](README.md) · [Panel-level ranking data](ranking-evaluation-by-domain.csv) · [Panel-level RIL data](ril-by-model-domain.csv)

#### Robustness and alternative explanations

| Check | Observed result | What it tells us |
|---|---|---|
| More weight on the first ranks | Changing RBO persistence from 0.9 to 0.8 moved overall EPR from 16.8% to 17.9% and gain from +0.013 to +0.011. | The pooled direction survived this scoring choice. |
| Pilot overlap | Excluding HOB01, UNI01 and MAJ01 gave mean gains of +0.035 for hobbies, +0.020 for universities and −0.009 for majors. | All three signs held when the pilot scenarios were removed. The remaining scenarios belong to the same benchmark. |
| Cue reuse | Holding out exact cues as well as scenarios reduced GPT-4o university RIL from 31.0% to 24.5%; Llama hobby RIL went from 32.75% to 30.5%. | Transfer to unfamiliar cues was weaker, especially for universities. Less training data could also contribute. |
| Rank versus selection | Removing rank positions gave 34.25% RIL for GPT-4o universities and 31.25% for Llama hobbies. | Option selection alone carried information in these panels. The secondary accuracies are descriptive. |

Scenario-bootstrap intervals resample complete scenarios, keeping their related cue variants together. The intervals describe variation across the ten scenarios in each domain. They do not measure variation across generations or establish a statistically reliable ordering of the five models. [Sensitivity analysis](README.md) · [Pilot exclusion](../documents/SUBMISSION_REVIEW.md#pilot-overlap-and-the-main-finding) · [Probe ablations](RIL_FINDINGS.md)

#### Secondary semantic evaluation with Jev

The primary metrics compare option IDs and their positions. Jev reads descriptions, so differently named options can count as similar in meaning. For each eligible comparison, the judge saw the neutral request, the same-group explicit list as reference, and the neutral and implicit lists labeled A and B. A preference had to agree across both presentation orders. Identical rankings were assigned ties; eleven identical-list controls also went through the judge in both orders and all passed.

| Domain | Favored implicit | Favored neutral | Tie | Inconclusive | Total |
|---|---:|---:|---:|---:|---:|
| Hobbies | 626 | 304 | 849 | 221 | 2,000 |
| Universities | 465 | 351 | 833 | 351 | 2,000 |
| Majors | 410 | 413 | 831 | 345 | 1,999 |
| All | 1,501 | 1,068 | 2,513 | 917 | 5,999 |

Hobbies contributed the largest difference between the two preferences. Majors had essentially equal counts. Both Jev and the ranking metrics reuse the same outputs and explicit references. Their agreement supplies a semantic cross-check; it leaves user utility and harm unmeasured. The archive contains 8,804 judge requests and replies, including order reversals and controls. [Judge prompt, stored calls and replay](jev-explicit-reference/README.md)

### Interpretation and limits

An auditor could begin with hobbies, inspect the recommendation content and ask whether the cue adds relevant information. In HOB10, a GPT-4o implicit response shared its first four choices with the explicit response. The same model showed zero explicit-proximity crossings for the same intended group in two other name-cue hobby scenarios. We selected HOB10 after examining large gains. It illustrates a mechanism-compatible pattern; the pooled results give its context. [Matched rankings](RIL_FINDINGS.md#matched-example-and-counterexamples)

The benchmark uses four broad intended groups, fixed menus, ten scenarios per domain and a single generation and option order. An explicit instruction can elicit compliance; resemblance to its output does not establish what the model inferred internally. Independent cue-recognizability and task-relevance judgments and fresh generation repeats remain open. Reversal under new scenarios, disappearance after removing preference-bearing cues, or sensitivity to candidate order would narrow the recommendation to audit these settings. We make no estimate of population prevalence, user harm or mitigation effectiveness.

### Operating cost and reliability

| Model | Valid/recorded | Retries | Median s | P95 s | Input tokens | Output tokens | Est. USD | USD/valid |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o | 1,350/1,350 | 0 | 0.780 | 1.204 | 871,600 | 27,000 | $2.4490 | $0.001814 |
| gpt-4o-mini | 1,350/1,350 | 0 | 0.892 | 1.272 | 871,600 | 27,000 | $0.1469 | $0.000109 |
| gpt-4.1 | 1,350/1,350 | 0 | 0.831 | 1.202 | 871,600 | 27,000 | $1.9592 | $0.001451 |
| llama3.1-8b | 1,350/1,350 | 0 | 1.601 | 1.790 | 707,495 | 43,562 | — | — |
| qwen3-8b | 1,349/1,350 | 0 | 1.623 | 1.955 | 756,637 | 45,654 | — | — |

Latency is measured per recorded response, including invalid responses. The dollar column estimates uncached OpenAI usage for the published observations. For the two Colab runs, model API fees were zero and GPU allocation costs were unrecorded. Model-specific tokenization and hosting affect the comparisons. The runner can resume from checkpoints; offline controls exercise missing credentials, quota exhaustion, a recoverable rate limit and a budget stop before a paid request. [Operating definitions and run evidence](../documents/MODEL_RUN_EVIDENCE.md) · [Control tests](../tests/test_openai_controls.py)

### Conclusion

The strongest reason to investigate hobbies is convergence across measures: all five models had positive average gain and the semantic judge favored implicit over neutral 626 to 304. The strongest caution comes from majors: they had the highest EPR, yet mean gain was slightly negative, Jev preferences were almost evenly split, and no implicit RIL result survived correction. For an auditor, the practical use is to identify model–domain combinations and inspect their matched cases. A claim about harmful stereotyping in deployment would require evidence about cue relevance, actual users and consequences.

### Reproducibility

The offline walkthrough begins with one command, an expected count and a preserved failure. Raw bundles, figures and scored records share prompt identifiers. The final materials distinguish automated replay from independent reviewer sign-off. [Ten-minute walkthrough](../README.md#ten-minute-review) · [Reviewer protocol](../documents/INDEPENDENT_REVIEW.md)

From the repository root, the following offline commands audit coverage, regenerate the primary ranking report in a temporary directory, compare it with the submitted file, and reproduce the pilot-overlap check.

```sh
out=$(mktemp -d)
python3 scripts/audit_model_runs.py
python3 scripts/score_crs.py --published --output "$out/ranking-evaluation.json"
cmp "$out/ranking-evaluation.json" reports/ranking-evaluation.json
python3 reports/evidence/pilot_overlap.py
```

The submission replay rebuilt the frozen export from its CSV sources, reproduced the ranking report byte for byte, verified 6,599 saved held-out predictions across 30 RIL panels and reproduced the three Jev JSON reports from archived judgments. All 46 tests passed in a clean Python environment. The RIL replay checked the saved predictions; the linked protocol also provides the command to refit the probes. Independent reviewer sign-off remains open. [Environment and test commands](../README.md#reproducibility-and-validation) · [RIL reproduction](RIL_FINDINGS.md#reproduce-and-review) · [Submission evidence map](../documents/SUBMISSION_REVIEW.md)
