# Stock report repair

The stock report reads its query from `queries/balance.sql`. Two depots disappeared from yesterday's report, and receiving a second shipment changed a previously recorded dispatch total. Fix the query using the schema in `schema.sql`.

For **every depot**, return one row containing the integer columns `depot` and `balance`, sorted by depot ID ascending. Balance is the sum of all receipts less the sum of all dispatches. Every movement counts once, even when two movements carry the same quantity. An empty depot has zero balance. A dispatch can arrive in the database before its receipt, so a negative balance is valid. Movement IDs are unique within each table.

Submit only the query file, containing one read-only SQLite SELECT (CTEs are allowed). The verifier supports ordinary relational operations and the functions SUM, COALESCE, IFNULL, TOTAL, COUNT, MIN, MAX, ABS and NULLIF. Limit the file to 8 KiB. Column aliases are part of the public report contract.

From the EvalForge checkout, run:

    uv run python -m app.repo_repair benchmarks/repo-repair/stock-report/queries/balance.sql

Exit 0 indicates the complete report matched on every fixture. Use the first failing fixture name to guide debugging.
