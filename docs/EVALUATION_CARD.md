# Evaluation card

## Decision this evaluation supports

Use the task-level evidence to investigate a change in responses on a specified dataset version and split. Review the same task inputs, generation settings, provider errors and assessment basis for each configuration. The task family is the resampling unit. A new model release, prompt or decoding setting can be evaluated with the same protocol.

The public collection contains 30 authored tasks. Its coverage, sample size and selection process limit claims about population-level model performance. Source exposure also limits conclusions about novel problem solving. Training improvements would require an actual intervention and an independent follow-up evaluation.

## Reading a task

Each objective rule produces a pass, fail or error with its criterion ID, expected behavior and observed response. Semantic criteria require a supported annotation. A score of 2 meets the anchor, 1 partially meets it and 0 fails it. The weighted task score ranges from 0 to 1. Failure of a critical criterion caps the score at zero. Binary success requires every criterion to meet its full anchor, so a positive fractional score can still accompany a failed task.

The recorded view uses the original automatic grades. In an adjudicated or judge view, inspect the applied event identifiers before comparing totals. A task without an applicable assessment retains its recorded result. A human's stated preference and a recomputed rubric preference are separate fields. A reviewer can prefer one response even when the objective outcomes tie. Exact quotation checks establish that an annotation cites words in the answer. Substantive support for the judgment still requires inspection.

## What enters each denominator

| Measure | Included evidence | Missing observations |
|---|---|---|
| Task success | Determined binary outcomes. An invalid completed response counts as unsuccessful. A known requirement violation can establish failure while another criterion is pending. | A provider error, grading error or unresolved outcome is excluded. |
| Objective success | Responses where all objective checks completed successfully or failed on their merits. | Unavailable or errored checks are excluded. |
| Criterion pass | Responses graded for that named criterion. Partial and failed scores are included in the denominator. | Missing and errored criterion scores are excluded. |
| Pairwise preference | Every recorded pair, in exactly one of A wins, B wins, tie or insufficient. | Incomplete assessments and generation failures route the pair to insufficient. |
| Paired regression | Task IDs with known binary success on both sides. | The report lists every excluded task. |
| Latency, tokens, cost | Recorded observations for the individual field. Cost uses operator-supplied pricing when available. | A null value indicates missing telemetry. Fixture latency measures local overhead. |

The independent human agreement calculation needs overlapping assignments. Read the shared task counts alongside kappa and check whether chance-corrected agreement is defined. A zero-review or one-review dataset cannot establish inter-rater reliability. The offline demonstration includes no human annotations.

## Worked reading of the development demonstration

Running the default fixture comparison on version 1.0.0 produced 40 response records for 20 tasks. Both profiles passed all objective checks on 15 of 20 tasks. The baseline had 13 successes among 18 determined outcomes. The candidate had 12 among 17. On the lamp study the baseline's causal verdict failed an objective check, which determines failure even while its explanation awaits review. The candidate's verdict passed, leaving its final outcome dependent on the explanation. This accounts for the unequal denominators.

Across the 17 pairs with two known binary outcomes, the candidate gained three tasks and lost four. Ten were unchanged. The paired success change was −1/17, or −5.9 percentage points. With seed 17, the middle 95% of 2,000 family resamples ranged from −35.3 to +23.5 percentage points. The observed families were selected by the benchmark authors, so this range describes sensitivity to the task mix. A population-level superiority claim would require a different sampling design.

On the conditional probability task, the baseline fixture answered 1/10 and the candidate answered 2/14. Conditioning on at least one tin disc leaves seven possible unordered pairs, only one of which has two tin discs. The numeric verifier accepts the candidate's equivalent fraction. On the dispatch task, the candidate supplied a callback number absent from the source. The field-level check identifies that regression even though both responses use valid JSON. These outcomes are properties of scripted profiles. They illustrate what to inspect in a live experiment.

Reproduce the example with `uv run python -m app.cli demo`. The command writes a new experiment and prints its export directory. Read its raw generation, rubric and per-criterion evidence in the JSON export. The [methodology](METHODOLOGY.md) specifies the scoring and bootstrap procedures. The [dataset card](DATASET_CARD.md) documents exposure and split construction.
