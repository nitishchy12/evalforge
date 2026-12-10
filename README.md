# EvalForge

**Evidence-based evaluation of LLM responses on original, versioned tasks.**

The React workspace opens at **http://localhost:8080** after `docker compose up --build`. It starts in read-only fixture mode. To review private runs, obtain the local token with `docker compose exec api python -m app.cli token` and enter it in **Settings → Connect**. The original Streamlit interface remains available at port 8501. [Frontend architecture and development](docs/workspace.md) · [Endpoint coverage](docs/frontend-review.md)

![Evaluation workspace, showing recorded outcomes and paired regressions](reports/screenshots/v1.1/dark-overview.png)

EvalForge includes four bounded engineering and evidence-grounding labs, an installable Python SDK, and versioned rubric authoring. Run `uv run evalforge labs list` to see the prompts and `uv run evalforge labs audit` to replay their controls. The dashboard includes **Benchmark labs** and **Rubric Studio**. Experimental exercises cover tool use, memory, retrieval, artifacts, reinforcement learning and imported transcripts. [SDK guide](docs/sdk.md) · [Lab specifications](benchmarks/labs/README.md) · [Experimental exercises](docs/extensions.md) · [Learning workshop](docs/handbook.md)

The 1.0 release suite passed **196 tests** on Linux with Python 3.12. The standalone SQL repair benchmark accepts two independently structured queries and rejects the broken starter. The SDK also supports historical response imports and statistical analysis. [SQL repair exercise](docs/repo-repair.md) · [Historical import guide](docs/archived-responses.md) · [Metric definitions](docs/metrics.md) · [Release scope](docs/phase-status.md)

A task success rate hides which answers improved and which got worse. In EvalForge's development demonstration, two scripted response profiles each satisfied every objective check on 15 of 20 tasks. Among the 17 tasks with a known binary outcome on both sides, the candidate improved on three and regressed on four. Selecting a task reveals the prompt, both responses, the criterion that changed and the supporting evidence. [Development report](reports/development/experiment.md)

EvalForge is an independent project by Nitish Kumar Choudhary. It runs on a Linux laptop with Python 3.12 and SQLite. The demonstration uses local fixtures, requires no GPU and makes no model API calls. [GitHub](https://github.com/nitishchy12) · [LinkedIn](https://www.linkedin.com/in/nitishchoudhary12/)

![Development dashboard with 20 executed tasks, 34 completed evaluations and six pending semantic assessments](reports/screenshots/overview.png)

## Run the offline demonstration

Use uv 0.11.32 on your PATH. On Linux with pipx installed, `pipx install 'uv==0.11.32'` installs this version in an isolated environment. From the project root, install the locked dependencies, validate the dataset and run both fixture profiles. The first dependency installation needs network access or a populated uv cache. [uv installation](https://docs.astral.sh/uv/getting-started/installation/)

```bash
uv sync --locked
uv run python -m app.cli audit
uv run python -m app.cli demo
```

The last command prints the experiment ID and export directory. Each run creates a separate experiment in `var/evalforge.db` and writes `experiment.json`, `experiment.csv` and `experiment.md` under `var/reports/<experiment-id>/`.

In one terminal, start the backend. In a second terminal, start the dashboard from the same project root.

```bash
uv run uvicorn app.api:app --host 127.0.0.1 --port 8000
```

```bash
uv run streamlit run dashboard/app.py --server.address=127.0.0.1 --server.port=8501
```

In your local terminal, run `uv run python -m app.cli token` to display the owner token. Enter it in the dashboard sign-in field. To try protected API operations in the interactive docs, use **Authorize** and enter the same bearer token.

Open **Overview** to inspect the run. In **Task inspection**, choose `instruction-dispatch` to compare a correctly reported missing callback number with a plausible invented number. **Failure analysis** exposes criterion evidence and the control battery. **Human review** supports blinded annotations. **Regression analysis** lists changed tasks and records a retain, reject or defer decision with a rationale. **Reports** exports the selected assessment basis. [Dashboard](http://127.0.0.1:8501) · [Interactive API reference](http://127.0.0.1:8000/docs)

### Docker Compose

Docker Engine and the Compose plugin can run both local services. These commands create the databases in the project's named volume and generate a fixture run visible in the dashboard.

```bash
docker compose up --build -d
docker compose exec api python -m app.cli demo
docker compose ps
docker compose exec api python -m app.cli token
```

Use the token displayed by the API container to sign in to the dashboard. Both published ports bind to loopback. Run `docker compose down` to stop the services. The named volume retains experiments. [Compose configuration](docker-compose.yml)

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
    T[Versioned tasks and controls] --> X[Experiment runner]
    X --> P[Fixture or provider]
    P --> G[(Raw generations)]
    G --> V[Deterministic checks]
    V --> S[(Grades and comparisons)]
    S --> R[Blinded review or swapped judge]
    R --> E[(Assessment events)]
    S --> A[Metrics and regression]
    E --> A
    A --> API[FastAPI and exports]
    API --> D[Streamlit dashboard]
```

SQLAlchemy persists the run configuration, task snapshots, raw responses, evaluations, pairwise comparisons and subsequent review decisions. The runner caps concurrency and reserves a request and spending budget before model collection. The FastAPI service exposes stored data to Streamlit, and Pandas and Plotly render tables and charts. NumPy and SciPy support paired analysis. SQLite is the local default, and the SQLAlchemy backend also accepts PostgreSQL through psycopg. [Architecture and interfaces](docs/ARCHITECTURE.md)

## Experiment API

With the local API running, this Bash example supplies the bearer header to curl on standard input. It creates a two-task development experiment, executes it once and inspects the exact responses and regression counts. It uses the default zero-cost fixture profiles.

```bash
api=http://127.0.0.1:8000
efcurl() {
  uv run python -m app.cli token | sed 's/^/Authorization: Bearer /' | curl --header @- "$@"
}
rid=$(efcurl -fsS -X POST "$api/experiments" -H 'Content-Type: application/json' \
  -d '{"name":"Dispatch and probability","task_ids":["instruction-dispatch","math-draw"]}' \
  | uv run python -c 'import json,sys; print(json.load(sys.stdin)["id"])')
efcurl -fsS -X POST "$api/experiments/$rid/execute" > /dev/null
efcurl -fsS "$api/experiments/$rid/raw/instruction-dispatch/B"
efcurl -fsS "$api/regression?baseline=$rid&candidate=$rid&base_side=A&cand_side=B&basis=recorded"
```

| Operation | Route |
|---|---|
| Check storage connectivity | `GET /health` |
| List dataset versions and tasks | `GET /datasets`, `GET /tasks?split=development`, `GET /tasks/{tid}` |
| Validate a task definition | `POST /tasks/validate` |
| Create, execute or inspect a run | `POST /experiments`, `POST /experiments/{rid}/execute`, `GET /experiments/{rid}` |
| Retrieve grading evidence | `GET /experiments/{rid}/results`, `GET /experiments/{rid}/pairs`, `GET /experiments/{rid}/report` |
| Open, submit and resolve a human review | `POST /experiments/{rid}/tasks/{tid}/blind`, `POST /reviews/{token}`, `POST /experiments/{rid}/tasks/{tid}/resolve` |
| Request a position-swapped judge | `POST /experiments/{rid}/tasks/{tid}/judge` |
| Analyze a change and record a decision | `GET /regression`, `POST /decisions` |
| Download JSON, CSV or Markdown | `GET /experiments/{rid}/export/{fmt}` |

The report, export and regression endpoints accept `basis=recorded`, `adjudicated` or `judge`. A cross-experiment comparison requires matching task snapshots and grading versions. The API serves its complete request and response schemas locally. [OpenAPI schema](http://127.0.0.1:8000/openapi.json)

## Configuration and live use

The default configuration uses the development split, seed 17, two concurrent generation workers and a zero-dollar budget. Supply `a` and `b` provider configurations in a create request to compare model identifiers, system prompts or generation settings. Export deployment values into the API process environment. The example environment file lists the supported variable names. [Environment example](.env.example)

The backend supports OpenAI Chat Completions, Anthropic Messages, Gemini generateContent and OpenAI-compatible endpoints on a numeric loopback address. To authorize paid execution, the operator supplies credentials, sets `EVALFORGE_ALLOW_LIVE=1`, registers an independently checked per-attempt ceiling for the specific provider and model, and chooses `max_requests` and `budget_usd` for the experiment. Local inference assumes an unmetered endpoint. A provider-side spending limit gives an additional boundary when a request times out after reaching the provider. Protocol tests use simulated transports. [Provider setup and pricing contract](docs/PROVIDERS.md)

For an authorized local prompt comparison, use the following experiment body in the API. Replace `local-model-id` with a model served by your own unmetered endpoint, export `EVALFORGE_ALLOW_LIVE=1` in the API process and keep all other generation settings equal. The example tests a proposed instruction prompted by an invented callback number. A new set of task families is needed for a subsequent release decision.

```json
{
  "name": "Missing callback instruction",
  "split": "development",
  "task_ids": ["instruction-dispatch"],
  "a": {"provider": "local", "model": "local-model-id", "max_retries": 0},
  "b": {"provider": "local", "model": "local-model-id", "max_retries": 0,
        "system": "Use the requested fallback when a source field is missing."},
  "max_requests": 2,
  "budget_usd": 0
}
```

Set `EVALFORGE_DATABASE_URL` to a SQLAlchemy `postgresql+psycopg` connection string to use an operator-provisioned PostgreSQL database. Set `EVALFORGE_API_URL` in the dashboard process to change its backend. Protect stored responses, review records and exports as evaluation data. The service requires an owner bearer token for data routes. The default local token resides in `var/access-token`. The health and API schema endpoints are public. A server operator may supply an `EVALFORGE_ACCESS_TOKEN` of 32–256 letters, digits, hyphens or underscores instead. The API is designed for one trusted local user. Public or shared deployment requires individual identities, per-role authorization, TLS and operational safeguards. [Security](docs/SECURITY.md)

## Verification and evidence

```bash
uv run ruff format --check app dashboard tests
uv run ruff check app dashboard tests
uv run mypy app dashboard
uv run pytest --cov=app --cov-report=term-missing
```

The December 8 baseline passed **118 tests** on Python 3.12.13. Its coverage measured **1,411 of 1,441 executable statements**. The expanded suite includes lab controls, SDK integration, versioned rubrics and dashboard grading. Run `make test` on the revision you are evaluating. [Baseline pytest output](reports/verification/pytest.txt) · [Baseline JUnit results](reports/verification/junit.xml) · [Hosted verification](https://github.com/nitishchy12/evalforge/actions)

The Docker image completed a 40-response fixture experiment with container networking disabled. The Compose services served the authenticated dashboard in Chrome. A separate PostgreSQL 16.14 smoke test stored four responses and two comparisons and opened a blind assignment. [Container run](reports/verification/container-smoke.json) · [Compose run](reports/verification/compose.json) · [PostgreSQL run](reports/verification/postgresql.json)

The objective control audit accepted 61/61 positive controls and rejected 33/33 labeled objective near misses on their targeted criterion. Five semantic near misses require review. [Case-level audit](reports/verification/control-audit.json)

| Recorded fixture outcome | Development | Held out |
|---|---:|---:|
| Objective task success, A and B | 15/20 each | 6/10 each |
| Task success among determined outcomes, A | 13/18 | 6/10 |
| Task success among determined outcomes, B | 12/17 | 5/9 |
| Paired gains / regressions / unchanged | 3 / 4 / 10 of 17 | 2 / 3 / 4 of 9 |
| Tasks excluded from paired binary analysis | 3/20 | 1/10 |
| Pairwise A wins / B wins / ties / insufficient | 4 / 3 / 10 / 3 of 20 | 3 / 2 / 3 / 2 of 10 |

An objective violation can determine binary failure while a semantic criterion is still pending. Consequently, a pair can enter binary regression analysis and still have insufficient evidence for a rubric preference. Both profiles are scripted. The full exports include responses, criterion evidence, missing measurements and the seeded family-resampling interval. [Development JSON](reports/development/experiment.json) · [Held-out JSON](reports/heldout/experiment.json) · [Response CSV](reports/development/experiment.csv)

The browser captures show the persisted development experiment at desktop size. [Model comparison](reports/screenshots/comparison.png) · [Task inspection](reports/screenshots/inspection.png) · [Regression analysis](reports/screenshots/regression.png)

## Repository guide

| Path | Contents |
|---|---|
| `app/` | Dataset schema and registry, providers, verifiers, rubrics, statistics, persistence, orchestration, API and CLI |
| `benchmarks/` | Original task records, split membership and checksum manifest |
| `dashboard/` | Streamlit workbench |
| `tests/` | Unit, property, adversarial and integration checks |
| `reports/` | Recorded experiments, validation results and dashboard captures |
| `docs/` | Methodology, research, cards, limitations, security and review evidence |
| `.github/workflows/` | Offline lint, typing, testing, coverage and container smoke workflow |

## Limits and next experiments

The 30 authored tasks sample narrow capabilities. Publishing the held-out split exposes it to future training and tuning. The report gives each rate's denominator and lists missing paired observations. Repeating a live request can yield a different output even with identical recorded settings. A follow-up study should use fresh restricted families, repeated generations and independent human ratings to calibrate a judge before drawing model-development conclusions. [Limitations](docs/LIMITATIONS.md) · [Independent review](docs/REVIEW_REPORT.md)

The research ledger links the primary papers and repositories behind the design decisions. The integration-by-parts course example has a separate attribution and contributes no data to either split. Source code is distributed under the MIT license. [Research](docs/RESEARCH.md) · [Course case study](docs/COURSE_CASE_STUDY.md) · [Portfolio and interview materials](docs/PORTFOLIO.md) · [License](LICENSE)

A worked feedback example follows the invented callback value from the raw response through the failing criterion to a proposed training demonstration and a fresh-task comparison. [From a failed criterion to the next experiment](docs/FEEDBACK.md)
