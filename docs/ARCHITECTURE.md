# Architecture

EvalForge processes two configurations against one frozen set of tasks. A run is the unit of persistence, cost reservation and comparison. The API and CLI call the same experiment service. The dashboard reads the API. It has no database or provider credentials.

```mermaid
flowchart TD
    Dataset[Task files and manifest] --> Registry[Schema and split validation]
    Registry --> Inputs[Run configuration and task snapshot]
    CLI[Offline CLI] --> Inputs
    API[FastAPI owner API] --> Inputs
    Inputs --> Collect[Budgeted concurrent collection]
    Collect --> Providers[Fixture or configured HTTP provider]
    Providers --> Raw[(Immutable generation records)]
    Raw --> Check[Deterministic checks]
    Check --> Grade[Criterion assessments]
    Grade --> Pair[Recorded paired preference]
    Raw --> Blind[Blinded human review]
    Raw --> Judge[Swapped model judge]
    Blind --> Ledger[(Review and adjudication records)]
    Judge --> Ledger
    Pair --> Analysis[Selected assessment basis and paired analysis]
    Ledger --> Analysis
    Analysis --> API
    UI[React and TypeScript workspace] --> API
    UI --> Fixtures[Read-only static fixture adapter]
    Analysis --> Export[JSON, CSV and Markdown]
```

## Interfaces

| Module | Input | Output and responsibility |
|---|---|---|
| `benchmark` | Manifest and development/held-out JSON arrays | Validated tasks, checked split digests and dataset fingerprint |
| `providers` | ProviderSpec and transmitted prompt | Generation envelope carrying returned model, timestamps, raw body, token usage, finish reason and attempt errors |
| `verifiers`, `numbers` | Frozen task and answer text | One pass, fail or error record per objective criterion, with observed behavior, evidence and metadata |
| `assessment` | Task, generation, objective checks, optional verified ratings | Completion, critical failure, within-task score, preference, aggregate rates, agreement and paired uncertainty |
| `judge` | Anonymous answers, reference, anchors and separate judge configuration | Both raw orderings, checked quotations, consistency decision and escalation reason |
| `storage`, `experiments` | Experiment configuration, assignment or analysis selection | Immutable snapshots, budget reservations, grading, append-only annotations, provenance and comparisons |
| `api`, `access` | Validated local HTTP requests and owner credential | OpenAPI contract, JSON results, typed review and experiment operations |
| `reporting`, `cli` | Stored report or original control set | Portable reports and offline entry points |
| `frontend/` | Authenticated API or published fixture adapter | React evaluation workspace, evidence drill-down and review |
| `dashboard/app.py` | Authenticated API results | Optional legacy views over measured data, blind review and decision recording |

## Execution and failure recovery

Creation checks the split, budgets and task IDs, then records the complete task definitions, controls and rubric alongside code and dependency fingerprints. The economic limit reserves the worst-case number of charged attempts, including retries. The configuration's request budget is shared with subsequent judge calls. A conditional database update claims a created run exactly once. Concurrent callers receive a conflict. Only the runner that owns the claim can start collection.

A bounded thread pool issues the two candidate requests per task. Each returned generation commits independently. Once collection finishes, grading reads those same observations and the frozen tasks. Both normalized results and their pairwise analysis commit together per task. The assembled response row also embeds its generation so an exported result is self-contained. A missing, invalid or failed observation carries its own status. Provider failures can finish the collection phase successfully while individual outcomes remain unavailable.

The lifecycle is `created → running → complete` or `running → failed`. An unhandled grading error marks the run failed and retains committed raw generations. An operating-system kill can leave a running claim behind. Inspect its raw records using the API, retain the database and use a fresh run ID to repeat a comparison. Automatic retries of an entire abandoned run could duplicate billed requests. The local service runs synchronously with bounded parallelism and has no distributed worker or lease coordinator.

## Review and statistical provenance

A unique assignment fixes the randomized order for each reviewer and task. The service checks quoted evidence against that displayed order, normalizes the stored labels and accepts one submission. Adjudication selects a named, sufficiently certain review and records the reason. Objective check results always determine objective criterion scores.

Reports default to the original automated assessments. The human-adjudicated and confirmed-judge views overlay eligible assessment events on those same generations. The report identifies applied event IDs. Regression and release decisions carry the selected basis and the exact event references used on each side. Conflicting or invalid judge output stays visible for inspection. A regression requires identical task snapshots and grading fingerprints. The pairing key is task ID.

## Storage and reproduction

SQLite and PostgreSQL use the same SQLAlchemy table definitions. Primary keys keep experiment, side and task identity unique. Separate tables store experiments, generations, evaluated responses, comparisons, blind assignments and annotation events. SQLite suits the single-owner workstation. PostgreSQL supports persistent storage across API restarts. Backups must include the database. A new, incompatible table layout would require an explicit migration before reusing an existing deployment.

Task and source fingerprints identify recorded inputs independently of a Git commit. An unborn repository or an image without Git records a null commit. Re-exporting a stored run makes no provider call. The export computes summaries using the installed analysis code. Preserve the lockfile, source checkout and exported report together when freezing a release decision.

The setup uses FastAPI's validated request/response models, SQLAlchemy's PostgreSQL dialect, React and TypeScript workspace controls and uv's frozen lockfile. [FastAPI](https://fastapi.tiangolo.com/), [SQLAlchemy PostgreSQL dialect](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html), [React workspace](workspace.md), [uv project locking](https://docs.astral.sh/uv/concepts/projects/sync/)
