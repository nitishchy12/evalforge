# Limits of the evidence

## Sampling and exposure

The release contains six English tasks per category, selected by the authors. A single result can change a category rate substantially. The default report counts one generation per configuration per task and uses only the responses with a known binary outcome for task success. Provider errors, reviewer abstention and unresolved semantic criteria can alter that denominator. Read the excluded task IDs before interpreting a change.

The repository contains prompts, scoring rules, answers and adversaries for both splits. Family labels and lexical overlap checks reduce accidental leakage between development and held-out tasks. They cannot identify every paraphrase or determine what a provider used during training. The authors and reviewers inspected both splits during quality assurance. An independent model-development decision requires fresh, access-controlled families after exposure. [Dataset card](DATASET_CARD.md)

## Fixture results and external services

The baseline and candidate fixtures select authored responses using the task ID. Their wins, errors and ties exercise the pipeline. They provide no evidence about a deployed model or the effect of training. Fixture latency measures local collection overhead, and token usage is unobserved. Provider protocol tests use simulated responses. Live services can change their accepted parameters, response schema, moderation, token accounting and model snapshot. Credentials and a separately authorized budget would be needed to verify each intended live deployment. Costs also depend on operator-supplied pricing and the treatment of failed attempts. [Provider guide](PROVIDERS.md)

## Correct answers and semantic judgments

Exact and numerical checks apply to the output languages stated in each prompt. A correct scalar demonstrates the requested result while leaving the reasoning path unknown. The computation task has a finite input domain and a small JSON expression language. Exhaustive behavior on this domain gives little information about general programming ability. Open-ended program repair would require a different benchmark and an independently reviewed execution facility.

A correct quotation can be irrelevant, and two assessors can interpret the same anchor differently. Model identity may be inferable from response wording. A judge can share biases with the models under evaluation, even when both response orders yield the same result. The supplied fixture experiments contain no human ratings or live judge calibration. Control error rates apply only to the labeled examples and exclude unresolved semantic controls. [Evaluation card](EVALUATION_CARD.md) · [Methodology](METHODOLOGY.md)

## Inference and operation

The family bootstrap measures how paired differences vary under resampling of these observed families. It does not establish representativeness. Computation of an exact McNemar p-value requires an explicit independence assumption. A decision should explain the practical cost of a specific regression alongside the aggregate change.

One service call executes an experiment synchronously with bounded generation concurrency. A successful claim prevents duplicate execution. An interruption can leave committed generations or grading records, and a hard process exit can leave the experiment marked running. Inspect the raw records and account for any provider charges before authorizing a fresh experiment. The checked-in service targets a trusted single-user host. The owner bearer token protects experiment routes. Multi-user deployment requires individual identities, per-role access controls, operational monitoring and recovery procedures. [Security guide](SECURITY.md)

Local verification covers SQLite, a PostgreSQL 16.14 smoke test, a networking-disabled Docker fixture run, authenticated Compose services and desktop Chrome rendering. The GitHub Actions workflow has yet to execute on a hosted runner in this project. [Verification records](../reports/verification/)

## Further validation

Evaluate fresh task families under repeated sampling to estimate within-model variance. Obtain independent human ratings and adjudicate disagreements before calibrating a live judge. Recheck provider billing and failure behavior on a small authorized development run before using a provider in a release comparison. The research ledger identifies the published foundations for these design choices. [Research](RESEARCH.md)
