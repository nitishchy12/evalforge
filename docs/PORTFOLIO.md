# EvalForge — Evidence-Based LLM Response Evaluation

[Explore the current React workspace](https://nitishchy12.github.io/evalforge/demo/). The earlier delivery milestones below are historical.

## Portfolio description

Built a Python framework for comparing LLM responses on 30 original tasks using deterministic checks, evidence-anchored rubrics and blinded review. Two offline fixtures each passed the objective checks on 15 of 20 development tasks. Pairing their results exposed three gains and four regressions among 17 tasks with known outcomes on both sides.

## Resume bullets

- Developed 30 versioned tasks across five capability areas, with validated schemas, reference derivations and targeted near misses. The objective verifiers accepted 61 positive controls and rejected 33 incorrect controls at their targeted criterion.
- Built a FastAPI experiment service and original v1.0 reviewer that preserve provider outputs, task snapshots, verifier evidence and blinded review decisions. Validated the application with 118 tests and 98% application line coverage, including a development workflow that persisted 40 fixture responses and 20 comparisons for export.
- Implemented paired regression analysis with family-level resampling and explicit missingness. On two scripted response profiles, the analysis identified three improvements, four regressions and three unresolved pairs despite equal objective success rates.

## Interview preparation

1. **Which question does this benchmark answer?** It asks whether a response satisfies the requests and constraints of a particular versioned task. On the development conditional-probability task, the reference is 1/7, and the candidate fixture's 2/14 receives credit. The task establishes the final value. A different prompt and rubric would be needed to evaluate the explanation.

2. **How did you test the checker independently of the reference?** The suite combines independent recomputation on selected tasks with alternative responses, property tests and targeted near misses. For example, all interleavings of two register updates can be enumerated independently to establish the set of reachable final states. A failing control identifies a problem in the task, checker or label that needs investigation.

3. **What would make a new held-out run independent?** Fix the candidate and the grading rules, hold out whole task families and restrict access to the new prompts and answers. Record exposure, use the reserved tasks once for the comparison and retire them after tuning. The public v1 split and its checksum identify the exact examples used. Neither proves that a model has never seen them.

4. **How does the system expose reward hacking?** A near miss targets one declared criterion. The dispatch fixture puts an invented callback number into otherwise valid JSON. A format-only grader would reward it. EvalForge checks the callback value independently of the object shape and records which criterion failed. A new suspected shortcut belongs in a labeled development control before changing release criteria.

5. **How do you resolve an ambiguous rubric judgment?** Check the criterion's basis against the prompt and read its 0–2 anchors. Have reviewers assess anonymous responses independently and quote exact supporting text. The adjudicator selects a sufficiently certain submission and supplies a reason. The report identifies its assessment basis and event IDs. A recurrent disagreement can motivate changes to the next rubric version.

6. **Which judge bias does response swapping detect?** A preference for the first displayed response maps to different canonical winners after reversal. EvalForge also compares the remapped criterion scores. An inconsistency, unsupported quote or abstention requires review. Agreement across positions leaves shared reasoning mistakes and preferences for verbosity possible.

7. **Why can equal objective success rates conceal a regression?** Each rate discards the identity of the tasks that passed. In the development fixtures both sides passed objective checks on 15/20 tasks, but the candidate improved on three and regressed on four among 17 common known task outcomes. The paired binary outcome includes semantic requirements. The seeded family bootstrap shows sensitivity to which observed families enter the comparison.

8. **What can be reproduced after a hosted model changes?** The run stores raw answers, exact task snapshots, model and generation settings, scoring evidence, hashes and the analysis seed. The selected historical responses can be compared or exported again without inference. A later request to the same provider alias can return different text. Preserve the raw report with any release decision.

9. **How do you evaluate a submitted implementation safely?** The standby-controller task accepts a bounded expression tree with integer leaves, one input variable and four operations. A small interpreter computes its value on every permitted input. Generated Python or shell is never launched. Enlarging that language would require new resource limits, validation and security review.

10. **How does the service avoid charging twice on a retried execute request?** A conditional database update moves a run from created to running and reserves its request and spending limits. Only the request that claims the row proceeds. Raw generations are committed before grading. On failure, a caller can inspect committed evidence and the status before considering a new run. Provider retries remain bounded, and an ambiguous timeout can still incur a charge.

The measured figures above come from the labeled controls and the recorded development fixture run. [Dataset card](DATASET_CARD.md) · [Experiment evidence](../reports/development/experiment.json) · [Executed tests and coverage](../reports/verification/pytest.txt)
