# EvalForge workspace design and interface verification

## Legacy inspection

The seven Streamlit views share a workspace radio selector, run selector and assessment basis. Five saved v1.0 screenshots show the state of a real development comparison. The overview carried the dataset version but placed configuration details below the chart. The model comparison made ties and insufficient evidence visible. Task inspection put both responses directly under the prompt. The failures table exposed the offending criterion but compressed longer evidence into a narrow row. The regression screen showed exclusions alongside improvements. These observations come from the original [overview](../reports/screenshots/overview.png), [comparison](../reports/screenshots/comparison.png), [inspection](../reports/screenshots/inspection.png), [failures](../reports/screenshots/failures.png) and [regression](../reports/screenshots/regression.png).

Design implications for v1.1 are to keep unscored samples and denominators visible, let reviewers inspect long passages, name the active mode and experiment before showing results, and preserve task identity when moving from a summary into evidence.

## Product research

Reviewed public documentation on 10 December 2026. These are interaction patterns derived from the publishers' public materials. No authenticated third-party workspace or private experimental data was used.

| Reference | Interaction worth preserving in an evaluation workspace |
| --- | --- |
| [Linear filters](https://linear.app/docs/filters) | Keyboard-accessible filtering and visible criteria make returning to a known subset straightforward. |
| [Vercel deployments](https://vercel.com/docs/deployments) | A run list needs status, identity and access to individual details. Creation and execution are distinct lifecycle events. |
| [LangSmith experiment comparisons](https://docs.langchain.com/langsmith/compare-experiment-results) | Align candidate answers by input so a reviewer can inspect a changed outcome. |
| [Braintrust comparison](https://www.braintrust.dev/foundations/comparing-experiments) | Show measured task-level differences alongside summary quality and cost. Preserve missing cost observations. |
| [Langfuse experiment UI](https://langfuse.com/docs/evaluation/experiments/experiments-via-ui) | Keep dataset version and candidate settings next to each comparison. |
| [Weights & Biases experiment tracking](https://docs.wandb.ai/support) | A named run carries metrics and configuration. An opaque ID is useful for exact lookup, while a human-readable name is better for navigation. |
| [Hugging Face Data Studio](https://huggingface.co/docs/hub/data-studio) | Dataset browsing benefits from filters and direct access to individual records. |
| [Grafana dashboards](https://grafana.com/docs/grafana/latest/visualizations/dashboards/) | Keep panel questions focused. Provide the underlying quantities in text for keyboard and screen-reader users. |
| [GitHub workflow logs](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs) | Expose summary status first, then the failing step and its evidence. |

## REST endpoint to workflow matrix

Paths below omit the local browser proxy prefix `/api`. OpenAPI at `/docs` exposes the runtime schemas. FastAPI protects evaluation data with the owner's bearer token. Only the health endpoint is deliberately unauthenticated among the listed application endpoints. The static demonstration reads published assets locally. The matrix identifies API contracts and where those data belong; some equivalent reads are combined by the report endpoint.

| API method and path | Interface responsibility |
| --- | --- |
| GET /health | Local backend readiness. A healthy server still requires valid credentials to open its workspace. |
| GET /datasets; GET /tasks; GET /tasks/{tid} | Dataset metadata, split browsing, task prompt, provenance, rubric and controls. The explorer can select a task from a split result. |
| POST /tasks/validate | Authoring validation and control audit for a submitted full task specification. Available directly through the API. |
| GET /experiments; GET /experiments/{rid} | Experiment selection, run configuration, lifecycle and inspection. |
| POST /experiments; POST /experiments/{rid}/execute | Local experiment creation and execution. Browser examples use offline fixture candidates. |
| GET /experiments/{rid}/report | Overview, model comparison, status, report inspection, failures, controls, evidence and judgments. |
| GET /experiments/{rid}/results; GET /experiments/{rid}/pairs | Alternative API reads for evaluated rows and paired decisions returned together by the report endpoint. |
| GET /experiments/{rid}/responses/{tid}/{side}; GET /experiments/{rid}/raw/{tid}/{side} | Individual canonical evaluation and raw generation. Canonical results belong in inspection views outside blinded grading. |
| GET /experiments/{rid}/export/{fmt} | Download a report in JSON, Markdown, HTML or CSV with its assessment basis. |
| GET /review-queue; POST /review-queue/{rid} | List eligible completed runs and retrieve identity-restricted task progress. The response contains no candidate names or canonical sides. |
| POST /review-queue/{rid}/tasks/{tid}/blind; POST /review-queue/draft/{token} | Retrieve a blinded assignment with supported draft fields, and save work in progress separately from the final judgment. |
| POST /experiments/{rid}/tasks/{tid}/blind; POST /reviews/{token} | Acquire one reviewer-specific assignment, then submit its evaluation against the displayed order. |
| POST /experiments/{rid}/tasks/{tid}/resolve; POST /experiments/{rid}/tasks/{tid}/judge | Adjudication with an existing assessed review and optional judge evaluation. Distinguish adjudication history from a new blind assignment. |
| GET /rubrics; GET /rubrics/{name}/{version}; POST /rubrics/validate; POST /rubrics | List, inspect, validate and save a versioned rubric. Persist accepted versions in local mode. |
| POST /experiments/{rid}/responses/{tid}/{side}/rubrics/{name}/{version} | Score an existing response using a saved rubric and record the observation. |
| GET /labs; GET /labs/experimental; GET /labs/{task}/assets/{name} | Read lab instructions, supported experimental tasks and allowlisted original assets. |
| POST /labs/{task}/grade; POST /labs/{task}/submissions; GET /labs/submissions/{record_id} | Grade a foundational response without saving, or persist an assessment and later retrieve it by ID. |
| GET /regression; POST /decisions | Compare matched task outcomes with specified sides and basis, then record an evidence-backed retain, reject or defer decision. |

## Reproduce browser verification

From a checkout with the Python dependencies installed, run these commands inside `frontend/`. Each invocation starts Vite on loopback port 4179 and FastAPI on 8129. The API uses a temporary SQLite database, an ephemeral test credential and disabled live provider execution.

```sh
npm ci
npx playwright install chromium
npm run test:e2e
```

For an installed desktop Chrome, set `EVALFORGE_CHROME` to its executable path. Set `EVALFORGE_CAPTURE=1` to regenerate the documented screenshots with the same tests. The checked-in captures should only be updated after inspecting their data, identities and rendered layout.
