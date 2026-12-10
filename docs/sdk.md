# SDK and CLI

Install the checkout with `uv sync --locked`. Use `uv build --wheel` to build a locally installable wheel. From an environment with that wheel installed, this example selects a fixture task and records both generations in the local database.

    from evalforge import Config, create, database, execute, export, load_tasks, report

    engine = database()
    try:
        task = next(t for t in load_tasks() if t.split == "development")
        run = create(engine, Config(task_ids=[task.id], concurrency=1))
        execute(engine, run)
        print(export(report(engine, run), "md")[0])
    finally:
        engine.dispose()

Use a temporary SQLite file URL for a disposable experiment. Worker threads share that file.

## Trusted custom scorers

    from evalforge import EvaluatorRegistry
    checks = EvaluatorRegistry[bool]()
    checks.register("queue-depth", lambda response: response.strip() == "7")
    assert checks.grade("queue-depth", "7")

Register Python functions explicitly in your application. The registry is process-local. Treat an extension as code with the privileges of its caller. For a dataset using the supplied task schema, `load_tasks(path)` checks the two split files and manifest. Use `verify(task, response)` to inspect criterion evidence directly.

## Four offline labs

Run `evalforge labs list` for task IDs, prompts and accompanying asset paths. Read the indicated assets, write a UTF-8 response file, and run `evalforge labs grade TASK FILE`. The command prints the individual checks and exits with status 1 for a rejected submission. Run `evalforge labs audit` to replay the labeled controls. The local API exposes the same catalog at `GET /labs` and accepts a JSON object with a string `response` at `POST /labs/{task}/grade`. Use the owner credential as for experiment routes.
