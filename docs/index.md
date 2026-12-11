# EvalForge

[Explore the read-only workspace](https://nitishchy12.github.io/evalforge/demo/) or [connect the workspace to a local API](workspace.md).

Run two candidate responses against the same versioned tasks, inspect every grading decision, and export the evidence. The default experiment runs locally using SQLite and two scripted providers.

## Open the local workspace

Run `docker compose up --build` and open [localhost:8080](http://localhost:8080). The public demo needs no installation.

## Five-minute CLI evaluation

From a checkout, run the following commands with Python 3.12 and uv installed.

    uv sync --locked
    uv run evalforge audit
    uv run evalforge demo

The final command prints an experiment ID and report directory. Open the Markdown report to see paired results, then look up an individual task in the JSON export. Unresolved semantic criteria are carried through to the aggregate. See [methodology](METHODOLOGY.md) for denominators.

## Work with the platform

- [How to use the Python SDK and grade a lab submission](sdk.md)
- [Provider configuration and cost controls](PROVIDERS.md)
- [Design of the experiment service](ARCHITECTURE.md)
- [Task collection and splits](DATASET_CARD.md)
- [Evaluation curriculum and exercises](handbook.md)
- [Historical comparison of explanations for integration by parts](COURSE_CASE_STUDY.md)
- [Security and deployment](SECURITY.md)
