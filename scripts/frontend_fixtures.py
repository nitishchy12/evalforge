"""Build the read-only browser bundle from reviewed public records, never a local database."""

import hashlib
import json
import shutil
from pathlib import Path

from app.extensions import audit_extensions, list_extensions
from app.labs import audit_labs, list_labs
from app.reporting import export

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend/public/fixtures"
APPROVED = {
    "development": "ef90141266c9594811711e61db8091cade25e7632c6820de57ab316d867ef4c4",
    "heldout": "cd0673909f452ff175016870d432316c59cddb8fc6c61761b18f87164a98bfea",
}


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for split, digest in APPROVED.items():
        raw = (ROOT / "reports" / split / "experiment.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Review the {split} public fixture before publishing")
        report = json.loads(raw)
        for fmt in ("json", "csv", "md", "html"):
            (OUT / f"{split}.{fmt}").write_text(export(report, fmt)[0], encoding="utf-8")
        runs.append({k: report[k] for k in ("id", "created", "config", "status", "provenance")})
    controls = {"foundational": audit_labs(), "experimental": audit_extensions()}
    labs = list_labs() + list_extensions()
    for lab in labs:
        lab["controls"] = [row for group in controls.values() for row in group if row["lab_id"] == lab["id"]]
    for name, value in {
        "runs": runs,
        "labs": labs,
        "lab-controls": controls,
    }.items():
        (OUT / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    for name in ("dispatch.svg", "bulletins.json"):
        shutil.copyfile(ROOT / "benchmarks/labs" / name, OUT / name)


if __name__ == "__main__":
    build()
