"""Capture the local dashboard from the same stored experiment used in a report."""

import argparse
import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=Path("reports/development/experiment.json"))
    parser.add_argument("--output", type=Path, default=Path("reports/screenshots/archive/streamlit-v1.0"))
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--token-file", type=Path, default=Path("var/access-token"))
    args = parser.parse_args()
    rid = json.loads(args.report.read_text())["id"]
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium")
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.goto(f"http://127.0.0.1:{args.port}")
        page.get_by_label("Owner token", exact=True).fill(args.token_file.read_text().strip())
        page.get_by_role("button", name="Open workspace").click()
        sidebar = page.get_by_test_id("stSidebar")
        experiment = sidebar.get_by_role("combobox", name="Experiment", exact=True)
        experiment.click()
        page.get_by_role("option", name=rid[:8], exact=True).click()
        for name, slug, ready in [
            ("Overview", "overview", "Compared configurations"),
            ("Model comparison", "comparison", "Pairwise outcomes"),
            ("Task inspection", "inspection", "Original automated preference"),
            ("Failure analysis", "failures", "Labeled verifier controls"),
            ("Regression analysis", "regression", "Record decision"),
        ]:
            sidebar.get_by_text(name, exact=True).click()
            if name == "Task inspection":
                page.get_by_role("combobox", name="Task", exact=True).click()
                page.get_by_role("option", name="math-draw", exact=True).click()
                page.get_by_text("1/10", exact=True).first.wait_for()
            page.get_by_text(ready, exact=True).first.wait_for()
            page.get_by_test_id("stStatusWidget").wait_for(state="hidden")
            assert not page.get_by_test_id("stException").count()
            if name == "Overview":
                assert (
                    "Development comparison"
                    in page.get_by_role("heading", level=1).all_text_contents()
                )
            page.screenshot(path=args.output / f"{slug}.png", animations="disabled")
        browser.close()


if __name__ == "__main__":
    main()
