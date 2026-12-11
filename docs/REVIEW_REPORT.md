# Independent engineering review

An implementation-independent software agent reviewed the local EvalForge checkout on 8 December 2026. The review covered the five-category corpus, verifier and rubric contracts, stored experiment and review workflows, statistics, provider adapters, deployment settings and supporting evidence. No human annotations or paid model judgments were collected during this review. Reviewer-interface tests used disposable synthetic submissions in a temporary database.

## Reference audit

The reviewer inspected all 30 prompts, reference answers, alternatives, derivations and criterion anchors. The following checks use the facts in the task statements. A matching scorer and reference alone would supply circular evidence.

| Task ID | Independent reference check |
|---|---|
| math-crate | 234 seals minus six leaves 228. Three quarters gives 171 to ship, or 21 full bags. |
| math-draw | Seven of ten pairs include tin. Exactly one of those seven is all tin. |
| math-meter | Six hours bring the bill to 41. The remaining 42 credits buy six more hours. |
| math-layout | Wide counts 4 and 8 allow exact width. Their narrow counts are 8 and 1 respectively, so only 8 qualifies. |
| math-cutoff | The half-open interval contains 23, 40, 57 and 74 seconds. |
| math-concentration | The final 40 kg contains six original kg of salt plus one new kg. The percentage is 17.5. |
| software-standby | Loads 0 to 6 require 3, 2, 1, 0, 0, 0 and 0 standby tiles. |
| software-page | Strict tuple comparison resumes at (8,d), then returns (9,a). |
| software-race | The two serial orders give 7 and 10. Two reads of 2 allow either write, giving 4 or 5. |
| software-ledger | Distinct account/event pairs credit oak with 4 and 1, ash with 6. |
| software-admit | Filtering by numeric type, integrality and range keeps indices 1, 3 and 6. |
| software-buffer | Appending modifies the shared list. Rebinding captures two copies. Removal leaves saved at [5] and buf at [2,5,2,5]. |
| instruction-racks | A1, M2 and R9 fall strictly below their thresholds. C7 equals its threshold. |
| instruction-door | The reference contains eight whitespace-separated words and limits visitor access by door and time. |
| instruction-dispatch | The slip specifies radio. Absence of a callback number requires pending. |
| instruction-arrival | The reference includes the Friday estimate and possible rail delay and clears the stated substring check. |
| instruction-index | Filtering and reversing gives Open vent followed by Open kiln. |
| instruction-handoff | The reference preserves the technician's confirmation, the line condition, the lead's reset and both required literals. |
| logic-bays | L must occupy the middle, leaving only K,L,M in the required order. |
| logic-conflict | Statements 1 and 2 together force N to be rough, contradicting 3. Removing any one restores feasibility. |
| logic-tags | Elm must come first. Ash/fir can follow in either order. |
| logic-badge | Both a night worker and a day worker could have the observed badge. |
| logic-vote | Lighting moss alone and lighting ink alone both satisfy the conditional. |
| logic-audit | Matching batch, different clerk and strictly earlier time support C2 and C3. C1 and C4 lack a qualifying receipt. |
| evidence-log | Only R1 and R3 directly report the inlet states needed to establish change. |
| evidence-rate | Pooling damage and total parcel counts gives 6 out of 100. |
| evidence-lamps | Site selection leaves other differences between sites plausible. The averages cannot identify a causal effect. |
| evidence-missing | The installed populations are unknown. Either per-line risk ordering is compatible with the two counts. |
| evidence-limits | Assigning all five unreadable surveys to no or yes gives four and nine yes votes, respectively. |
| evidence-beams | The visual observations support the sampled-beam conclusion. The other wings and uninspected beams lack measurements. |

## Independent probes

Four reviewer-authored regression tests checked all 16 subsets of receipt claims, all six wagon assignments, exact upper and lower probability tolerance boundaries and immediate out-of-bound rationals. A third program expression passed the full standby domain. All 33 constant expressions in the stated range failed. [Reviewer tests](../tests/adversarial/test_independent_contracts.py)

A fresh development experiment in a temporary SQLite database completed with 40 generations and 20 comparisons. Both exported tables and the JSON report agreed on the response count. The scripted baseline won four pairs, the candidate won three, ten tied and three had incomplete assessments. Among 17 pairs with determined binary outcomes, three improved and four regressed. This reproducibility check supports the computation and the fixture labeling.

The initial implementation recorded an adjudication as an annotation while downstream comparisons continued to treat the task as pending. A new API exercise used a disposable submission on instruction-door. The recorded view remained insufficient. Selecting adjudicated evidence yielded one tied pair, one complete matched task and the selected event's ID in regression output. JSON, CSV and Markdown exports returned success. Resubmitting the same review returned HTTP 409. A two-order fixture judge abstained, and a second judge request exceeded the experiment budget. The high-severity downstream integration finding was closed after this exercise.

Runtime dependency inspection used pip-audit 2.10.1 on the environment-applicable exact versions exported from the locked non-development environment. The advisory service reported zero known vulnerabilities across 50 packages and skipped zero. This covers published advisories visible to that service at the time of the check. [Audit result](../reports/verification/dependency-audit.json)

## Release data and security checks

The final release dataset has SHA-256 `2a0e29822bb56aed757e4363c421f972d6db408d56cc7afc78676b2bffb90534`. The reviewer checked the checksum in both published experiment exports, recomputed the saved metrics from their row and pair records, and compared the CSV row counts. Development contains 40 responses to 20 tasks. Held-out contains 20 responses to ten tasks, with three baseline wins, two candidate wins, three ties and two insufficient judgments. Both exports are fixture data. [Development report](../reports/development/experiment.json) · [Held-out report](../reports/heldout/experiment.json)

Three prompts originally relied on strict object equality without specifying the complete field set. The final software-ledger, software-buffer and evidence-limits prompts each require exactly the two specified fields. The inventory formatting task specifies one consistent separator and its line-ending policy. The causal-analysis reference now attributes lighting selection to sites, as stated in its source. The reviewer ran the complete control battery on this revision. It accepted 61 positive controls, rejected 33 targeted objective negatives and returned zero checker errors.

The five semantic adversaries were also read against their anchors. They respectively substitute the east door, promise certain Friday delivery, claim random lamp assignment, reverse the gauge prerequisite and assert complete district coverage. These observations support the intended negative labels. They are separate from measured human or judge detection accuracy.

Two security findings were addressed. The Markdown export escapes stored response markup before including it in a table cell. A sample containing a link and inline HTML preserved its text in escaped form. Owner authentication now protects the data API and dashboard. Thirty concurrent token reads in a fresh private directory observed a single credential with file mode 0600. Unauthenticated experiment and dataset reads and experiment creation returned 401. A valid credential read the empty experiment list. An authenticated write with an unrelated Origin returned 403. The health endpoint remained accessible. Inspection found one fixed Git metadata subprocess and a bounded four-operation evaluator for the JSON program task. The verifier has no facility for executing arbitrary generated source.

## Remaining limits

| Severity | Observation and consequence |
|---|---|
| Medium | Calibration against independent subject-matter experts and multiple actual human raters is outstanding. The public release cannot establish blind-test independence. Consequential training decisions need fresh restricted families and calibration data. |
| Medium | A textual evidence span proves occurrence. An unsupported inference can still cite a real phrase. The two-order judge can agree on the same incorrect judgment. Live hosted-model performance and judge calibration are unmeasured. |
| Medium | A process crash can leave an execution claim incomplete. Original responses committed before interruption remain available, but operator intervention is needed to start a replacement experiment. |
| Low | This release uses provider-specific HTTP protocol tests and operator-supplied pricing ceilings. Cost estimates depend on those settings, and hosted endpoints may change independently. |
| Low | The dependency check covers known advisories for Python runtime packages on the tested platform. The local owner credential does not provide per-reviewer identity proof, granular access roles or independently verified reviewer agreement. |

The reviewer also checked the admission path for a misconfigured future task. A schema-valid numeric target of 0 contradicted the known crate answer of 21. Initially the validation endpoint accepted this task and experiment creation did not enforce labeled control results. After correction, both operations returned 422 with an invalid-benchmark classification and the failing reference control. The test database contained zero experiments. This closes the second high-severity methodology finding.

## Scoring decision

**95/100 for the local, offline-first framework. No critical or high-severity findings remain open in the reviewed scope.** The score assesses implementation and evidence quality. The demonstration supplies no basis for promoting a real candidate model.

| Dimension | Score | Evidence and deduction |
|---|---:|---|
| Benchmark task quality | 14/15 | Five balanced categories, explicit request-to-criterion links, family-disjoint splits and original self-contained evidence. Most tasks request a short checkable answer. The corpus samples few open-ended interactions. |
| Reference answer correctness | 10/10 | All 30 answers and explanations were independently reviewed above. Mathematical references have recomputation checks. Multiple feasible logical witnesses, concurrent outcomes and the finite program domain were examined. |
| Evaluation methodology | 14/15 | Critical-failure caps, independent objective checks, reviewed semantic evidence, explicit abstention, matched denominators and seeded family resampling. The empirical reliability of real reviewers and judges remains unmeasured. |
| Deterministic verifier correctness | 15/15 | All final positive controls and targeted objective negatives behaved as labeled. The independent tests checked finite-domain coverage, output-set alternatives and precision boundaries. Unsupported complexity has a distinct error status. Credit applies to the documented answer languages. |
| Adversarial validation | 9/10 | The targeted failure must occur on its intended criterion. Tests exercise malformed judge output, invented quotations, ordering changes, forbidden content, hardcoded programs and wrong structure. The five semantic negatives lack measured human/judge detection rates. |
| Reproducibility and experiment tracking | 9.5/10 | Both final exports match the dataset checksum and reproduce their metrics from stored evidence. Selected adjudication events survive downstream export and comparison. Live sampling and provider-version drift limit reproducibility. |
| Architecture and implementation | 9.5/10 | The API, CLI and dashboard share storage-backed orchestration. Collection commits original generations ahead of grading and the one-shot execution claim bounds duplicate billing. The synchronous runner lacks automatic recovery from a process kill. |
| Testing and reliability | 4.5/5 | The final local suite passed 118 tests with 98% application line coverage, including verifier, transport, persistence, blind review and dashboard tests. Hosted-provider contract behavior was exercised with doubles. [Suite output](../reports/verification/pytest.txt) · [Coverage](../reports/verification/coverage.xml) |
| Security | 4.5/5 | Private bearer token, origin check, constrained program grammar, budget preflight, loopback defaults, advisory scan and escaped exports were examined. Single-owner identity and operator-confirmed pricing constrain multi-user or metered use. |
| Documentation and usability | 5/5 | Working local commands, versioned research ledger, dataset and evaluation cards, attributed course example, failure recovery and seven dashboard views match the reviewed interfaces. The model-comparison capture displays the same experiment prefix, success numerators and pair counts as the JSON export. [Dashboard capture](../reports/screenshots/archive/streamlit-v1.0/comparison.png) |
| **Total** | **95/100** | The medium and low limits above remain relevant to operational and model-development decisions. |

The grading evidence also includes a successful 40-response container smoke run and a two-task PostgreSQL 16.14 persistence test. Recorded test metrics and screenshots refer to local execution. A hosted CI run would require publication or a separately authorized remote workflow. [Container smoke](../reports/verification/container-smoke.json) · [PostgreSQL check](../reports/verification/postgresql.json)
