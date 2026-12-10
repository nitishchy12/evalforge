# Contributing

Run `make setup`, `make lint`, `make typecheck`, `make test` and `make benchmarks` on a checkout. Include the commands and observed results with your change. Write original tasks and document permission for each external asset. Keep candidate responses, credentials and private datasets out of example commits.

For a task change, specify its observable contract and accepted output forms. Include a reference, a different correct answer and a near miss. Describe which requirement each control exercises. Recompute versioned manifest checksums when changing dataset bytes. Treat tuning against public items as exposure. Preserve existing run snapshots and explain how results from different versions compare.

A rubric review checks atomic criteria, explicit anchors, evidence requirements, critical failures, ties and missing data. A release review installs the wheel outside the checkout, runs both fixture splits and controls, tests authentication and review persistence, builds the documentation and inspects the actual release asset. Breaking public SDK or dataset-format changes require a major version and migration notes.
