"""Run a local fixture experiment and export its recorded evidence."""

import argparse
import json
from pathlib import Path

from app.access import owner_token, state_directory
from app.benchmark import load_tasks
from app.experiments import Config, check_limits, create, estimate, execute, report
from app.reporting import export
from app.storage import database
from app.verifiers import control_report


def main():
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("token", help="Display the local owner credential for the API and dashboard")
    demo = subs.add_parser("demo", help="Run both fixture profiles and save exports")
    demo.add_argument("--output", type=Path, default=Path("var/reports"))
    demo.add_argument("--split", choices=["development", "heldout"], default="development")
    run = subs.add_parser("run", help="Run an experiment from a JSON configuration")
    run.add_argument("config", type=Path)
    run.add_argument("--dry-run", action="store_true", help="Validate inputs and budget")
    run.add_argument("--output", type=Path, default=Path("var/reports"))
    download = subs.add_parser("export", help="Export a persisted run to standard output")
    download.add_argument("id")
    download.add_argument("format", choices=["json", "md", "csv", "html"])
    audit = subs.add_parser("audit", help="Validate the dataset and its labeled controls")
    audit.add_argument("--output", type=Path)
    labs = subs.add_parser(
        "labs", help="List offline lab tasks, grade a response or audit controls"
    )
    lab_action = labs.add_subparsers(dest="action", required=True)
    lab_action.add_parser("list")
    lab_action.add_parser("audit")
    grade = lab_action.add_parser("grade")
    grade.add_argument("task")
    grade.add_argument("response", type=Path, help="UTF-8 response file")
    args = parser.parse_args()
    if args.command == "export":
        engine = database()
        try:
            print(export(report(engine, args.id), args.format)[0], end="")
        except KeyError:
            parser.error("Unknown experiment")
        finally:
            engine.dispose()
        return
    if args.command == "labs":
        from app.labs import audit_labs, grade_lab, list_labs

        if args.action == "list":
            print(json.dumps(list_labs(), indent=2))
        elif args.action == "audit":
            cases = audit_labs()
            print(json.dumps(cases, indent=2))
            if not all(case["matched"] for case in cases):
                raise SystemExit(1)
        else:
            try:
                with args.response.open(encoding="utf-8") as stream:
                    response = stream.read(8193)
                if len(response) > 8192:
                    raise ValueError("response exceeds 8192 characters")
                result = grade_lab(args.task, response)
            except (OSError, KeyError, ValueError) as exc:
                parser.error(str(exc))
            print(json.dumps(result, indent=2))
            if not result["passed"]:
                raise SystemExit(1)
        return
    if args.command == "token":
        print(owner_token())
        return
    if args.command == "audit":
        results = control_report(load_tasks())
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        print(json.dumps({k: v for k, v in results.items() if k != "cases"}, indent=2))
        if results["false_positives"] or results["false_negatives"] or results["errors"]:
            raise SystemExit(1)
        return
    if args.command == "run":
        try:
            config = Config.model_validate_json(args.config.read_bytes())
            tasks = [
                t.id
                for t in load_tasks()
                if t.split == config.split and (not config.task_ids or t.id in config.task_ids)
            ]
            if not tasks or set(config.task_ids) - set(tasks):
                raise ValueError("Unknown task or split mismatch")
            attempts, cost = estimate([config.a, config.b], len(tasks))
            check_limits(config, attempts, cost)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if args.dry_run:
            print(
                json.dumps(
                    {"tasks": tasks, "maximum_attempts": attempts, "reserved_usd": str(cost)}
                )
            )
            return
    else:
        config = Config(split=args.split)
    if args.output.parts[:1] == ("var",):
        state_directory()
    engine = database()
    try:
        rid = create(engine, config)
        execute(engine, rid)
        data = report(engine, rid)
        folder = args.output / rid
        folder.mkdir(parents=True, exist_ok=False)
        for fmt in ("json", "csv", "md"):
            (folder / f"experiment.{fmt}").write_text(export(data, fmt)[0], encoding="utf-8")
        print(
            json.dumps(
                {
                    "id": rid,
                    "mode": data["provenance"]["mode"],
                    "rows": len(data["rows"]),
                    "pairs": len(data["pairs"]),
                    "exports": str(folder),
                }
            )
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
