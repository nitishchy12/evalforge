# Repair a repository's stock report

Work in `benchmarks/repo-repair/stock-report`. Read the repository's README and schema, then repair `queries/balance.sql`. The artifact is the same SQL file a reporting application would execute. The fixture includes receipt and dispatch ledgers, idle depots, duplicate movement quantities, and out-of-order stock records.

From the EvalForge root:

    uv run python -m app.repo_repair benchmarks/repo-repair/stock-report/queries/balance.sql
    uv run pytest -q tests/unit/test_repo_repair.py

Each scenario builds a fresh database in RAM. An independent Python accumulator produces the expected balance for every depot. The grader checks column names, integer types, ordering, cardinality and values. A correlated-subquery implementation and a union-and-group implementation both pass. The starter drops idle depots, a set-union mutation loses repeated quantities, and a clamped-balance mutation hides outstanding dispatches. Inspect the examples under `benchmarks/repo-repair/controls` after attempting the repair.

The only candidate artifact consumed is a bounded UTF-8 query file. The verifier owns its schema, initializes it from trusted code, restricts reads to three synthetic tables, limits SQL functions and VM instructions, and caps the number of fetched rows. Repository SQL, scripts and hooks beside the submitted query do not run. This command is a local Linux tool tested on bundled, finite fixtures. Its controls do not establish safety for a public service that hosts arbitrary programs. [SQLite guidance on untrusted inputs](https://www.sqlite.org/security.html)
