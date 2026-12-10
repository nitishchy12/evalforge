"""Portable exports from stored observations."""

import csv
import html
import io
import json
import re
from typing import Any

from fastapi.encoders import jsonable_encoder


def export(report: dict[str, Any], fmt: str) -> tuple[str, str]:
    if fmt == "html":
        summary, _ = export(report, "md")
        return (
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>EvalForge experiment report</title><main><h1>Experiment evidence</h1>"
            '<pre style="white-space:pre-wrap">' + html.escape(summary) + "</pre></main></html>",
            "text/html",
        )
    if fmt == "json":
        return json.dumps(
            jsonable_encoder(report), ensure_ascii=False, indent=2, allow_nan=False
        ), "application/json"
    if fmt == "csv":
        target = io.StringIO(newline="")
        writer = csv.writer(target)
        writer.writerow(
            (
                "experiment",
                "mode",
                "assessment_basis",
                "assessment_event",
                "task",
                "category",
                "side",
                "model",
                "generation_status",
                "evaluation_status",
                "success",
                "score",
                "response",
            )
        )
        for row in report["rows"]:
            gen, ev = row["generation"], row["evaluation"]
            values = (
                report["id"],
                report["provenance"]["mode"],
                report["basis"],
                row.get("assessment_event_id"),
                row["task_id"],
                row["category"],
                row["side"],
                gen["model"],
                gen["status"],
                ev["status"],
                ev["success"],
                ev["score"],
                gen["text"],
            )
            writer.writerow([spreadsheet_text(x) for x in values])
        return target.getvalue(), "text/csv"
    if fmt != "md":
        raise ValueError("Unsupported export format")
    lines = [
        "# EvalForge experiment report",
        "",
        f"Experiment {report['id']}",
        "",
        f"Mode • {report['provenance']['mode']} · Assessment basis • {report['basis']}",
        "",
        f"Dataset {report['provenance']['dataset_version']} · {report['config']['split']} split · {len(report['tasks'])} assigned tasks",
        "",
        f"Dataset SHA-256 `{report['provenance']['dataset_sha256']}`",
        "",
        "| Side | Configured model | Successful / determined tasks | Provider errors / attempts |",
        "|---|---|---:|---:|",
    ]
    for side, s in report["metrics"]["sides"].items():
        success, errors = s["success"], s["provider_error"]
        lines.append(
            f"| {side} | {report['config'][side.lower()]['model']} | {success['count']}/{success['denominator']} | {errors['count']}/{errors['denominator']} |"
        )
    lines += [
        "",
        "## Paired judgments",
        "",
        "| Task | Preference | Evidence and improvement |",
        "|---|---|---|",
    ]
    for p in report["pairs"]:
        note = markdown_cell(p["rationale"] + " " + p["improvement"])
        lines.append(f"| {p['task_id']} | {p['preference']} | {note} |")
    lines += [
        "",
        "## Interpretation",
        "",
        (
            "Rates describe this task set. Missing reviews and infrastructure errors reduce the applicable denominators. "
            "Fixture outcomes measure scripted examples. The JSON export includes raw evidence, uncertainty, review records and control results."
        ),
    ]
    return "\n".join(lines) + "\n", "text/markdown"


def markdown_cell(value: str) -> str:
    # Prevent inline HTML, Markdown links/images, and table boundaries in quoted model text.
    plain = html.escape(" ".join(value.splitlines()), quote=False)
    return re.sub(r"([\\`*_{}\[\]()#+.!|~])", r"\\\1", plain)


def spreadsheet_text(value: Any) -> Any:
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value
