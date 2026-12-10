# Evaluation methodology

## Unit of comparison

Compare two generations for the same task snapshot. The prompt, request, constraints, grading anchors and critical conditions are fixed before collection. Inspect each provider's recorded settings when attributing differences to a change. A model version, decoding change and new instruction introduced together constitute one bundled intervention. For the original tasks, all transmitted instructions are visible in the prompt.

Preference comparison follows the paired design used by Chatbot Arena. EvalForge's small authored corpus supports within-task decisions. A population leaderboard would require a sampling design, independent judgments and substantially broader coverage. [Chatbot Arena methodology](https://arxiv.org/abs/2403.04132)

## From observations to a decision

1. Preserve generation failures, invalid outputs and raw responses. Provider failures make task completion unknown. Invalid generation records count as unsuccessful attempts in task success and appear separately in the invalid-response rate.
2. Run all declared objective checks. A verifier error makes the overall result unavailable. Successful checks on other criteria can still contribute to their individual criterion rates.
3. A deterministic pass receives two points and a failure receives zero. A semantic reviewer applies the task's three anchors. Zero indicates failure, one partial fulfillment and two full fulfillment. Missing semantic evidence leaves the criterion pending. For each side, the quote must be a literal substring of that response. A matching substring establishes provenance. Assessing whether it supports the rationale requires substantive review.
4. Divide each criterion's points by two and weight by the task's declared rubric. Any zero on a critical criterion caps the task score at zero. Failed critical conditions, other failures and partial fulfillment have critical, major and minor severity respectively. Task **success** requires every criterion to pass. A failed criterion establishes failure even if other ratings are pending. Task **score** is unavailable until all criteria are rated, except when the critical cap already determines it.
5. Compare only fully assessed, valid pairs. A critical failure on one side favors the other side. Dual critical failures tie at zero. Otherwise higher rubric score wins, with equal scores tied. The record names the criterion, cites observed evidence and proposes a requirement to address. Each task has its own scale. Reports aggregate binary completions and criterion outcomes.

## Review and bias

Reviewers receive anonymous, randomly ordered responses. The server checks both sides against the same rubric before mapping the labels back to their configuration. An uncertain reviewer can submit partial evidence with an explicit abstention. Independent submissions are retained. Adjudication selects an existing certain review, records the decision reason and recalculates semantic criteria. Objective checks remain authoritative even when a subjective judgment conflicts. Keep original machine judgments visible alongside subsequent adjudications.

The optional model judge receives the task and rubric with the two responses delimited as untrusted data. Evaluate both response orders, map the second vote back to the original order, and send inconsistent results to review. Blinding and paired swaps address specific order effects. Judges can still prefer their own style, length, or persuasive presentation. Inspect a sample of complete assessments before interpreting judge preferences. Automated checks establish quote occurrence and schema validity. They cannot prove that a judge ignored an instruction embedded in an answer. [MT-Bench judge analysis](https://arxiv.org/abs/2306.05685)

Agreement uses independent human submissions with a common assignment and the same canonical side labels. For each reviewer pair, report the shared task count, raw preference agreement and unweighted Cohen’s kappa. Abstention is a distinct preference category. Matched criterion ratings also yield linearly weighted kappa on the ordered 0–2 scale. The ordinal denominator counts matched criterion/side ratings, so it can exceed the task count. Kappa equals one minus observed disagreement divided by the disagreement expected under the reviewers’ empirical marginals. It is undefined for fewer than two observations or zero expected disagreement. Agreement cannot establish correctness. [Inter-coder agreement](https://aclanthology.org/J08-4004/)

## Denominators and uncertainty

| Measurement | Counted observations |
| --- | --- |
| Task, category and instruction success | Responses with known binary success in that group |
| Objective success | Responses with a complete, error-free objective assessment |
| Criterion pass | Resolved ratings of that task-specific criterion, including partial fulfillment in the denominator |
| Critical failure | Responses whose critical conditions can be classified |
| Provider error, invalid output, evaluation error and pending review | Generation records for that side |
| Pairwise preference | All recorded comparisons, including ties and insufficient evidence |
| Mean latency, token totals, cost total | Available observations for each field, with a separate coverage count |
| Adversarial detection | Labeled negative examples with an objective target and successful verifier execution |
| Positive-control rejection | Labeled reference/alternative observations with successful verifier execution |

Missing values are represented by JSON null. A denominator of zero has no rate. Selective outages or unresolved judgments can change the composition of the evaluated subset. Report those counts together with success rates.

The paired regression analysis joins task IDs and computes (improvements − regressions) / complete pairs. Missing tasks and unknown success are listed in the excluded set. Cluster resampling draws the observed families with replacement 2,000 times, keeping all paired task outcomes within each drawn family together. It returns the middle 95% of resampled task-weighted differences when at least two families are present. The seed makes the resampling reproducible. With a convenience sample of authored tasks this interval describes sensitivity to the observed family mix. A population confidence interpretation would additionally require representative, exchangeable families. A zero-width interval can result from identical observed differences. [Paired bootstrap design](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)

The Python regression interface also accepts `independent_tasks=True`. With a unique family for each complete pair and at least one discordant observation, this requests an exact two-sided McNemar test using the binomial distribution of improvements among discordant pairs under equal marginals. The caller must justify task independence. The default omits the p-value. No release decision automatically follows from a test. [Exact McNemar test](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html), [SciPy binomial test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html)

## Closing the feedback loop

Select a development failure, read its exact criterion and trace, and propose one change. A worked correction can become an SFT demonstration. Human preferences can inform a reward model, and a deterministic check can serve as a verifiable reward after adversarial calibration. Increasing the proxy score alone can conceal a new failure. Compare the baseline and candidate on the same fresh task snapshot, inspect every improvement and regression, and record a retain, reject or defer decision with supporting evidence. Collect a new split after exposure. EvalForge records comparisons and feedback. Training and model-weight updates occur in a separate system.
