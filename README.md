# EvalForge

**[Open the evaluation workspace →](https://nitishchy12.github.io/evalforge/demo/)** · [Documentation](https://nitishchy12.github.io/evalforge/) · [Releases](https://github.com/nitishchy12/evalforge/releases)

Compare two responses on the same task, inspect the criterion that changed, and trace a regression back to the original evidence. The public React and TypeScript workspace uses recorded, scripted experiments. No account, API key or paid model call is needed.

![Overview: category success rates, regressions and pending reviews](reports/screenshots/v1.1/dark-overview.png)

## Explore the workspace

| Workspace | What to look for |
|---|---|
| [![Model Arena](reports/screenshots/v1.1/model-arena.png)](reports/screenshots/v1.1/model-arena.png) | **Model Arena** — compare the prompt, both answers and their evidence. The public comparison is a recorded replay. |
| [![Benchmark Explorer](reports/screenshots/v1.1/benchmark-explorer.png)](reports/screenshots/v1.1/benchmark-explorer.png) | **Benchmark Explorer** — filter tasks by domain or split, then inspect requirements and controls. |
| [![Rubric Studio](reports/screenshots/v1.1/rubric-studio.png)](reports/screenshots/v1.1/rubric-studio.png) | **Rubric Studio** — inspect score ranges, weights and behavioral anchors. |
| [![Human Review](reports/screenshots/v1.1/human-review.png)](reports/screenshots/v1.1/human-review.png) | **Human Review** — the authenticated local workflow keeps model identities hidden and persists judgments. |
| [![Regression Analysis](reports/screenshots/v1.1/regression-analysis.png)](reports/screenshots/v1.1/regression-analysis.png) | **Regression Analysis** — distinguish improvements, regressions and inconclusive pairs, then inspect changed criteria. |

[Full-size gallery, including light theme and mobile](reports/screenshots/v1.1) · [Browser verification and limits](docs/frontend-review.md)

## Run locally

```sh
docker compose up --build -d
```

Open **[EvalForge on localhost:8080](http://localhost:8080)**. The default stack starts the workspace and FastAPI only. To create a private fixture run, execute `docker compose exec api python -m app.cli demo`. Obtain the owner token with `docker compose exec api python -m app.cli token` and enter it under **Settings → Connect**. Keep this token private. Stop with `docker compose down`; the named volume retains experiments.

[Source development](docs/workspace.md) · [Python SDK and CLI](docs/sdk.md) · [API reference on localhost](http://localhost:8000/docs)

## Benchmark and evaluation

| Category | Development | Held out | Example assessment |
|---|---:|---:|---|
| Mathematical reasoning | 4 | 2 | Verify a conditional probability, accepting equivalent fractions and stated numerical tolerances |
| Software engineering | 4 | 2 | Enumerate reachable concurrent outcomes or test a small program on its complete input domain |
| Instruction following | 4 | 2 | Count words objectively and review whether a rewrite preserves its original meaning |
| Logical reasoning | 4 | 2 | Verify a valid assignment among multiple acceptable witnesses |
| Evidence-grounded analysis | 4 | 2 | Separate a reported association from a causal claim using supplied records |

The registry validates task IDs, checksums, requests, constraints, criterion weights, references and split membership. Every task includes a derivation, at least one valid alternative and a near miss. The primary grade uses exact or normalized text, exact rational arithmetic with explicit tolerances, structured JSON, literal constraints or controlled program behavior as appropriate. Five tasks also need a semantic judgment. A pending semantic criterion leaves a successful completion unconfirmed. A known critical violation caps the score at zero. A verifier error leaves task success unknown. [Dataset card](docs/DATASET_CARD.md) · [Evaluation card](docs/EVALUATION_CARD.md)

Human reviewers receive shuffled anonymous responses and task-specific anchors. A definitive review requires a criterion rating and an exact quote from each displayed response for every criterion. The optional model judge receives both orderings. A changed preference or criterion score, an unsupported quote or a disagreement with the verified rubric sends the pair to review. Aggregates can use the original grades, recorded human adjudications or accepted judge assessments. Each export records its assessment basis. [Methodology](docs/METHODOLOGY.md)

## Architecture

```mermaid
flowchart LR
    Browser[React / TypeScript workspace] -->|public read-only| Fixtures[Published fixture reports]
    Browser -->|local authenticated API| API[FastAPI]
    API --> Engine[Evaluation engine]
    SDK[Python SDK] --> Engine
    CLI[CLI] --> Engine
    Engine --> Checks[Providers and deterministic verifiers]
    Engine --> DB[(SQLAlchemy: SQLite or PostgreSQL)]
```

Vite builds the workspace; TanStack Query manages run requests and Recharts displays recorded metrics. FastAPI exposes experiment, review and export operations. Local writes persist through SQLAlchemy. The public demo reads fixed reports without contacting the API. [Development report](reports/development/experiment.md) · [Held-out report](reports/heldout/experiment.md) · [SQL repair exercise](docs/repo-repair.md) · [Architecture](docs/ARCHITECTURE.md) · [API-to-interface matrix](docs/frontend-review.md)

## Limits and next experiments

The 30 authored tasks sample narrow capabilities. Publishing the held-out split exposes it to future training and tuning. The report gives each rate's denominator and lists missing paired observations. Repeating a live request can yield a different output even with identical recorded settings. A follow-up study should use fresh restricted families, repeated generations and independent human ratings to calibrate a judge before drawing model-development conclusions. [Limitations](docs/LIMITATIONS.md) · [Independent review](docs/REVIEW_REPORT.md)

The research ledger links the primary papers and repositories behind the design decisions. The integration-by-parts course example has a separate attribution and contributes no data to either split. Source code is distributed under the MIT license. [Research](docs/RESEARCH.md) · [Course case study](docs/COURSE_CASE_STUDY.md) · [Portfolio and interview materials](docs/PORTFOLIO.md) · [License](LICENSE)

A worked feedback example follows the invented callback value from the raw response through the failing criterion to a proposed training demonstration and a fresh-task comparison. [From a failed criterion to the next experiment](docs/FEEDBACK.md)
