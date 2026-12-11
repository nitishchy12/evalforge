# Requirements and verification

The existing empty checkout was used as the dedicated project directory. The initial design selected five capability categories, an offline-first collection path and distinct deterministic, human and model assessments. This matrix records the evidence available at delivery.

| Brief sections | Delivered implementation | Verification and scope |
|---|---|---|
| 1–2 | Primary-source research, training context and attributed public course example | [Research ledger](RESEARCH.md) and [case study](COURSE_CASE_STUDY.md). Both benchmark splits exclude the course example. |
| 3–4, 22 | Locked Python stack, bounded collection, separate scoring and persistence interfaces | [Architecture and data flow](ARCHITECTURE.md), [dependency resolution](../uv.lock) |
| 5–7 | Thirty original tasks, 39 criteria, family-disjoint splits, version and content validation | [Dataset card](DATASET_CARD.md), [independent review of every reference](REVIEW_REPORT.md) |
| 8, 13 | Four HTTP adapters, offline fixtures, checked quotations, two-order judge and escalation | [Protocols and budget assumptions](PROVIDERS.md), [transport tests](../tests/unit/test_providers.py), [judge tests](../tests/adversarial/test_judge.py). Hosted inference remains unmeasured. |
| 9–11, 14 | Numeric equivalence, structured data, format constraints, bounded program interpretation, task-specific rubrics and critical failures | [All labeled control outcomes](../reports/verification/control-audit.json). Five semantic adversaries await human or model calibration. |
| 12, 15–17 | Blind review, adjudication, evidence-backed preference, agreement, paired uncertainty, regression and decisions | [Methods](METHODOLOGY.md), [evaluation card](EVALUATION_CARD.md), [feedback example](FEEDBACK.md), [review integration tests](../tests/integration/test_api.py) |
| 18–20 | Immutable run inputs, raw generations, annotated assessments, API, React evaluation workspace and portable reports | [Development export](../reports/development/experiment.json), [held-out export](../reports/heldout/experiment.json), [browser captures](../reports/screenshots/v1.1/) |
| 21, 24 | Unit, property, adversarial and integration tests, local type/lint checks, Docker and CI definition | [Test record](../reports/verification/pytest.txt), [coverage](../reports/verification/coverage.xml), [Compose verification](../reports/verification/compose.json), [CI](../.github/workflows/check.yml). See the [hosted workflows](https://github.com/nitishchy12/evalforge/actions) for revision-specific results. |
| 23 | Owner authentication, local bind, restricted provider settings, spending/attempt ceilings and non-execution of arbitrary programs | [Security boundary](SECURITY.md), [runtime dependency audit](../reports/verification/dependency-audit.json) |
| 25–26, 30 | Reproducible installation, measured reports, screenshots, submissions and interviews | [README](../README.md), [portfolio](PORTFOLIO.md), [known limitations](LIMITATIONS.md) |
| 27–29, 31 | Specialist research, benchmark/verifier, assessment/frontend, QA, documentation and independent review agents, with backend and integration handled by the primary engineer | [Independent score and findings](REVIEW_REPORT.md), [PostgreSQL smoke evidence](../reports/verification/postgresql.json) |

## Design risks identified before implementation

Publishing a held-out split exposes its tasks. A local review system cannot guarantee future provider behavior or reviewer independence. The implementation freezes task definitions, inputs and grade evidence, constrains the code language and requires an explicit budget for paid execution. Private test families, operator deployment controls and independent human calibration remain necessary for consequential decisions.
