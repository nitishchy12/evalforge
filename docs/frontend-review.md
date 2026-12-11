# EvalForge workspace design and interface verification

## Legacy inspection

The seven Streamlit views share a workspace radio selector, run selector and assessment basis. Five saved v1.0 screenshots show the state of a real development comparison. The overview carried the dataset version but placed configuration details below the chart. The model comparison made ties and insufficient evidence visible. Task inspection put both responses directly under the prompt. The failures table exposed the offending criterion but compressed longer evidence into a narrow row. The regression screen showed exclusions alongside improvements. These observations come from the original [overview](../reports/screenshots/archive/streamlit-v1.0/overview.png), [comparison](../reports/screenshots/archive/streamlit-v1.0/comparison.png), [inspection](../reports/screenshots/archive/streamlit-v1.0/inspection.png), [failures](../reports/screenshots/archive/streamlit-v1.0/failures.png) and [regression](../reports/screenshots/archive/streamlit-v1.0/regression.png).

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

Paths below omit the local browser proxy prefix `/api`. OpenAPI at `/docs` exposed 37 application operations in the verified build. FastAPI protects evaluation data with the owner's bearer token. Only the health endpoint is deliberately unauthenticated among the listed application endpoints. The static demonstration reads published assets locally. Some equivalent reads are combined by the report endpoint; a row does not imply that the browser calls every URL in that row.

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
| POST /experiments/{rid}/tasks/{tid}/blind; POST /reviews/{token} | The original assignment route remains available to existing callers; the browser uses the review queue above and submits against the displayed order through the token route. |
| POST /experiments/{rid}/tasks/{tid}/resolve; POST /experiments/{rid}/tasks/{tid}/judge | Explicit unblinded adjudication of an existing assessment in the UI. Invoking an optional model judge is an API workflow; viewing its recorded assessment is not a fresh invocation. |
| GET /rubrics; GET /rubrics/{name}/{version}; POST /rubrics/validate; POST /rubrics | List, inspect, validate and save a versioned rubric. Persist accepted versions in local mode. |
| POST /experiments/{rid}/responses/{tid}/{side}/rubrics/{name}/{version} | Score an existing response using a saved rubric and record the observation. |
| GET /labs; GET /labs/experimental; GET /labs/{task}/assets/{name} | Read lab instructions, supported experimental tasks and allowlisted original assets. |
| GET /labs/controls | Re-run the installed lab controls and inspect their expected and observed verdicts in Benchmark labs; the public demo reads published control results. |
| POST /labs/{task}/grade; POST /labs/{task}/submissions; GET /labs/submissions/{record_id} | Browser grading persists a local assessment and returns the saved result. Stateless grading and later retrieval by ID are also available through the API. |
| GET /regression; POST /decisions | Compare matched task outcomes with specified sides and basis, then record an evidence-backed retain, reject or defer decision. |

## Reproduce browser verification

From a checkout with the Python dependencies installed, run these commands inside `frontend/`. Each invocation starts Vite on loopback port 4179 and FastAPI on 8129. The API uses a temporary SQLite database, an ephemeral test credential and disabled live provider execution.

```sh
npm ci
npx playwright install chromium
npm run test:e2e
```

For an installed desktop Chrome, set `EVALFORGE_CHROME` to its executable path. Set `EVALFORGE_CAPTURE=1` to regenerate the documented screenshots with the same tests. The checked-in captures should only be updated after inspecting their data, identities and rendered layout.

## Results and visual review

18 Playwright checks passed together in 53.5 seconds, using one Chrome worker, no retries and real FastAPI/SQLite. They cover the 13 demo routes with API access denied, real experiment execution, byte-for-byte comparison of a browser download with the canonical API CSV, persisted regression decisions, lab assessment, blind drafts and submission, adjudication, rubric application, auth rejection, credential loss on reload, keyboard navigation and recovery from a failed fixture fetch. These tests do not invoke a paid model, perform a multi-user penetration test or prove screen-reader interoperability.

The gallery contains actual browser captures; the local review uses a disposable reviewer and scripted responses. The [dark overview](../reports/screenshots/v1.1/dark-overview.png) and [light overview](../reports/screenshots/v1.1/light-overview.png) keep chart colors distinct on both surfaces. Bar values can also be read as a table. The [mobile overview](../reports/screenshots/v1.1/mobile-overview.png) wraps the metrics into two columns and replaces the rail with a menu. Long experiment names are shortened in the phone selector, with the selected name still visible in the overview context.

| Screen, 1440 × 960 | What was inspected |
| --- | --- |
| [Experiment directory](../reports/screenshots/v1.1/experiment-directory.png) and [detail report](../reports/screenshots/v1.1/experiment-details.png) | Separate selected run, lifecycle, assessment basis, raw metrics and provenance; long structured data scroll inside the disclosure. |
| [Benchmark explorer](../reports/screenshots/v1.1/benchmark-explorer.png) | Consistent task-card alignment; previews end in an ellipsis and link to the complete contract. |
| [Model Arena](../reports/screenshots/v1.1/model-arena.png) and [human review](../reports/screenshots/v1.1/human-review.png) | Published replay explicitly identifies canonical sides; the local queue displays Response A and B without those model names. |
| [Rubric Studio](../reports/screenshots/v1.1/rubric-studio.png) | Scale, anchors, criticality and evidence requirements are separately labeled; the public sandbox explains that it does not persist edits. |
| [Failure](../reports/screenshots/v1.1/failure-analysis.png) and [regression](../reports/screenshots/v1.1/regression-analysis.png) analysis | Expanded records reveal the actual response or changed criterion and an inspection link; inconclusive tasks are not counted as regressions. |

The browser suite checked desktop (1440 × 960), laptop (1280 × 800), tablet (820 × 1180) and phone (390 × 844). There was no document-level horizontal overflow on the tested routes. The keyboard skip link focused the main landmark; command search selected a route; the chart's alternative table exposed the candidate headers and category rows. In the CSS palette, muted body text against the card background measures 7.48:1 in dark mode and 6.46:1 in light mode. Both bar colors measure at least 4.94:1 against their card backgrounds. These are selected contrast pairs, not a WCAG conformance certification. Safari/VoiceOver, Firefox and real touch devices were not tested.

## Production performance sample

Five cold browser contexts loaded the static production build over uncompressed loopback HTTP in desktop Chrome 157.0.8103.50. The viewport was 1440 × 960, reduced motion on, with no synthetic CPU/network throttling. Elapsed navigation time when Playwright observed the first visible category chart was **1.021–1.239 s, median 1.136 s**. Concurrent test activity and the observation interval influence this timing; it is not LCP or a Lighthouse score. The sum of completed Resource Timing `transferSize` values at that point was **1,132,620 bytes** per load, excluding the navigation document. Each trace showed one run-list read and one development-report read. Review Markdown and the code editor were not downloaded by the overview. Vite reports the on-demand editor JavaScript at about 2.79 MB minified (715 kB gzip), so opening an editor on a slow network is a remaining cost.
