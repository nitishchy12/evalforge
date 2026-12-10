"""Local Streamlit workbench. Launch from the project root with streamlit run."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

Data = dict[str, Any]
DOCS = Path(__file__).resolve().parents[1] / "docs"
PAGES = (
    "Overview",
    "Model comparison",
    "Task inspection",
    "Failure analysis",
    "Regression analysis",
    "Human review",
    "Rubric studio",
    "Benchmark labs",
    "Reports",
)
BASES = {
    "recorded": "Original automated grades",
    "adjudicated": "Human adjudications over automated grades",
    "judge": "Confirmed judge ratings over automated grades",
}
COLORS = {"A": "#237665", "B": "#6553B2"}
STYLE = """
<style>
[data-testid="stSidebar"] {border-right:1px solid #cdd9d5;}
[data-testid="stMetric"] {background:var(--secondary-background-color);border:1px solid rgba(119,153,143,.35);border-radius:10px;padding:.8rem 1rem;}
[data-testid="stMetricLabel"] {font-weight:600;}
h1,h2,h3 {letter-spacing:-.025em;}
[data-testid="stMainBlockContainer"] {padding-top:2.7rem;max-width:1550px;}
</style>
"""


def request(
    method: str, path: str, *, body: Any = None, params: Any = None, download: bool = False
) -> Any:
    base = os.getenv("EVALFORGE_API_URL", "http://127.0.0.1:8000")
    try:
        with httpx.Client(base_url=base, timeout=60, trust_env=False) as client:
            response = client.request(
                method,
                path,
                json=body,
                params=params,
                headers={"Authorization": f"Bearer {st.session_state.get('access_token', '')}"},
            )
    except httpx.RequestError as exc:
        raise RuntimeError(
            "The evaluation API is unavailable. Check its address and server status."
        ) from exc
    if not response.is_success:
        try:
            error = response.json()
            message = error.get("message") or error.get("error") or "Request failed."
        except (ValueError, AttributeError):
            message = "Request failed."
        raise RuntimeError(f"API returned {response.status_code}. {message}")
    return response.content if download else response.json()


def percent(rate: Data) -> str:
    if rate["rate"] is None:
        return "—"
    return f"{rate['rate']:.0%} ({rate['count']}/{rate['denominator']})"


def metric_cards(cards):
    for col, (label, value) in zip(st.columns(len(cards)), cards, strict=True):
        col.metric(label, value)


def category_chart(report: Data):
    data = []
    for side, stats in report["metrics"]["sides"].items():
        for category, rate in stats["category"].items():
            data.append(
                {
                    "Category": category.replace("_", " ").capitalize(),
                    "Side": side,
                    "Success": rate["rate"],
                    "Passed": rate["count"],
                    "Assessed": rate["denominator"],
                }
            )
    if not data:
        st.info("Category results appear after the first task is evaluated.")
        return
    fig = px.bar(
        pd.DataFrame(data),
        x="Category",
        y="Success",
        color="Side",
        color_discrete_map=COLORS,
        barmode="group",
        hover_data=["Passed", "Assessed"],
        height=300,
    )
    fig.update_layout(
        margin={"t": 3, "b": 5, "l": 0, "r": 10},
        legend={"orientation": "h", "y": 1.15},
        bargap=0.28,
        yaxis={"range": [0, 1.03], "tickformat": ".0%"},
        xaxis_title=None,
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def overview(report: Data):
    config, meta = report["config"], report["provenance"]
    rows = report["rows"]
    st.caption(
        f"{meta['mode'].capitalize()} · {config['split'].capitalize()} split · Dataset {meta['dataset_version']}"
    )
    st.title(config["name"])
    evaluated = sum(r["evaluation"]["status"] == "evaluated" for r in rows)
    failures = sum(
        r["evaluation"]["status"] in ("invalid", "provider_error", "evaluation_error") for r in rows
    )
    pending = sum(r["evaluation"]["status"] == "pending_review" for r in rows)
    metric_cards(
        [
            ("Executed tasks", len({r["task_id"] for r in rows})),
            ("Completed evaluations", evaluated),
            ("Pending review", pending),
            ("Invalid or errored", failures),
        ]
    )
    st.subheader("Task success by category")
    category_chart(report)
    st.caption(
        "Task success includes responses with a known binary result. Hover over each bar for its denominator."
    )
    st.subheader("Compared configurations")
    st.dataframe(
        [
            {
                "Side": s.upper(),
                "Provider": config[s]["provider"],
                "Requested model": config[s]["model"],
                "Observed model": ", ".join(
                    sorted(
                        {
                            str(r["generation"]["model"])
                            for r in rows
                            if r["side"] == s.upper() and r["generation"].get("model")
                        }
                    )
                )
                or "—",
                "Temperature": config[s].get("temperature"),
                "Output token limit": config[s].get("max_tokens"),
            }
            for s in ("a", "b")
        ],
        hide_index=True,
        width="stretch",
    )
    with st.expander("Experiment configuration and provenance"):
        st.json(
            {
                "id": report["id"],
                "created": report["created"],
                "status": report["status"],
                "config": config,
                "provenance": meta,
            }
        )


def comparison(report: Data):
    m = report["metrics"]
    st.title("Model comparison")
    st.caption(report["provenance"]["mode"].capitalize())
    tbl = []
    for side, s in m["sides"].items():
        tbl.append(
            {
                "Side": side,
                "Model": report["config"][side.lower()]["model"],
                "Task success": percent(s["success"]),
                "Objective success": percent(s["objective_success"]),
                "Critical failures": percent(s["critical_failure"]),
                "Instruction success": percent(s["instruction_success"]),
            }
        )
    st.dataframe(tbl, hide_index=True, width="stretch")
    category_chart(report)
    st.subheader("Pairwise outcomes")
    metric_cards(
        [
            (label, percent(m["pairwise"][p]))
            for p, label in (
                ("A", "A wins"),
                ("B", "B wins"),
                ("tie", "Ties"),
                ("insufficient", "Insufficient"),
            )
        ]
    )
    st.subheader("Generation telemetry")
    telemetry = []
    for side, s in m["sides"].items():
        for name, v in [
            ("Mean latency (ms)", s["mean_latency_ms"]),
            ("Known cost (USD)", s["cost_usd"]),
            *[(f"Total {k} tokens", item) for k, item in s["tokens"].items()],
        ]:
            telemetry.append(
                {
                    "Side": side,
                    "Measure": name,
                    "Value": v["value"],
                    "Observed responses": v["denominator"],
                }
            )
    st.dataframe(telemetry, hide_index=True, width="stretch")
    interval(m["paired"])


def interval(data: Data):
    ci = data["bootstrap_95"]
    if ci is not None:
        st.caption(
            f"The middle 95% of {data['bootstrap_samples']:,} paired family resamples span {ci[0]:+.1%} to {ci[1]:+.1%} in candidate success change ({data['families']} observed families). This measures sensitivity to the observed task mix."
        )


def inspection(report: Data):
    st.title("Task inspection")
    tasks = {t["id"]: t for t in report["tasks"]}
    tid = st.selectbox("Task", tasks)
    task = tasks[tid]
    st.subheader("Prompt")
    st.text(task["prompt"])
    with st.expander("Requests, constraints and reference"):
        st.json(
            {
                "requests": task["requests"],
                "constraints": task["constraints"],
                "reference": task["reference"],
                "explanation": task["reference_explanation"],
            }
        )
    by_side = {r["side"]: r for r in report["rows"] if r["task_id"] == tid}
    for col, side in zip(st.columns(2), ("A", "B"), strict=True):
        with col:
            st.subheader(f"Response {side}")
            if side in by_side:
                row = by_side[side]
                st.code(
                    row["generation"].get("text") or "(No response text)",
                    language=None,
                    wrap_lines=True,
                )
                st.caption(row["evaluation"]["status"].replace("_", " ").capitalize())
                for c in row["evaluation"]["criteria"]:
                    with st.expander(f"{c['criterion_id']} · {c['status']}"):
                        st.text(c["expected"])
                        st.text(c["evidence"] or "Evidence pending")
            else:
                st.info("Awaiting generation.")
    for p in report["pairs"]:
        if p["task_id"] == tid:
            basis = report.get("basis", "recorded")
            st.subheader(
                {
                    "recorded": "Original automated preference",
                    "adjudicated": "Preference with adjudicated ratings",
                    "judge": "Preference with confirmed judge ratings",
                }[basis]
            )
            st.text(p["rationale"])
            st.caption("Improvement")
            st.text(p["improvement"])
    resolved = [
        a["data"]
        for a in report["annotations"]
        if a["task_id"] == tid and a["kind"] == "resolution"
    ]
    if resolved:
        st.subheader("Adjudicated assessments")
        for observation in resolved:
            st.text(
                f"Review by {observation['selected_reviewer']}. Human preference {observation['human_preference']}."
            )
            st.text(observation["reason"])
            st.text(observation["pair"]["rationale"])
            with st.expander("Adjudicated scoring evidence"):
                st.json(observation["evaluations"])


def failures(report: Data):
    st.title("Failure analysis")
    stats = report["metrics"]["sides"]
    st.dataframe(
        [
            {
                "Side": side,
                "Provider errors": percent(s["provider_error"]),
                "Invalid outputs": percent(s["invalid_response"]),
                "Evaluation errors": percent(s["evaluation_error"]),
                "Pending review": percent(s["pending_review"]),
            }
            for side, s in stats.items()
        ],
        hide_index=True,
    )
    failed = []
    tasks = {t["id"]: t for t in report["tasks"]}
    for row in report["rows"]:
        for c in row["evaluation"]["criteria"]:
            if c["status"] in ("fail", "partial", "error"):
                failed.append(
                    {
                        "Task": row["task_id"],
                        "Category": row["category"],
                        "Side": row["side"],
                        "Criterion": c["criterion_id"],
                        "Outcome": c["status"],
                        "Evidence": c["evidence"],
                        "Requirement": c["expected"],
                    }
                )
    st.subheader("Observed criterion failures")
    if failed:
        st.dataframe(failed, hide_index=True, width="stretch")
        with st.expander("Authored common mistakes for affected tasks"):
            st.json({item["Task"]: tasks[item["Task"]]["common_mistakes"] for item in failed})
    else:
        st.info("No failing criterion observations in this experiment.")
    st.subheader("Labeled verifier controls")
    c = report.get("controls") or {}
    if not c.get("cases"):
        st.info("This experiment has no stored verifier control results.")
    else:
        metric_cards(
            [
                ("Accepted incorrect", f"{c['false_positives']} / {c['negatives']}"),
                ("Rejected correct", f"{c['false_negatives']} / {c['positives']}"),
                ("Errors", c["errors"]),
                ("Manual controls", c["manual_cases"]),
            ]
        )
        st.dataframe(
            [
                {
                    k: x[k]
                    for k in (
                        "task_id",
                        "control",
                        "criterion_id",
                        "expected",
                        "observed",
                        "status",
                    )
                }
                for x in c["cases"]
            ],
            hide_index=True,
            width="stretch",
        )
    st.subheader("Judge checks")
    judges = [a for a in report["annotations"] if a["kind"] == "llm_judge"]
    if judges:
        st.json(judges)
    else:
        st.caption("No judge assessments have been recorded.")


def regress(report: Data, runs: list[Data]):
    st.title("Regression analysis")
    complete = [r for r in runs if r["status"] == "complete"]
    if not complete:
        st.info("A completed experiment is required.")
        return
    names = {r["id"]: f"{r['config']['name']} · {r['id'][:8]}" for r in complete}
    ids = list(names)
    selected = ids.index(report["id"]) if report["id"] in names else 0
    left, right = st.columns(2)
    with left:
        baseline = st.selectbox(
            "Baseline experiment", ids, format_func=names.__getitem__, index=selected
        )
        bs = st.selectbox("Baseline side", ("A", "B"))
    with right:
        candidate = st.selectbox(
            "Candidate experiment", ids, format_func=names.__getitem__, index=selected
        )
        cs = st.selectbox("Candidate side", ("A", "B"), index=1)
    query = {
        "baseline": baseline,
        "candidate": candidate,
        "base_side": bs,
        "cand_side": cs,
    }
    if "basis" in report:
        query["basis"] = report["basis"]
    data = request("GET", "/regression", params=query)
    metric_cards(
        [(k.capitalize(), len(data[k])) for k in ("improved", "regressed", "unchanged", "excluded")]
    )
    st.caption(f"{data['denominator']} paired task observations.")
    interval(data)
    st.dataframe(
        [
            {"Outcome": k.capitalize(), "Task": tid}
            for k in ("regressed", "improved", "unchanged", "excluded")
            for tid in data[k]
        ],
        hide_index=True,
        width="stretch",
    )
    with st.form("release_decision"):
        selection = st.selectbox("Candidate decision", ("retain", "reject", "defer"), index=None)
        rationale = st.text_area("Decision rationale")
        submit = st.form_submit_button("Record decision")
    if submit:
        if not selection or not rationale.strip():
            st.error("Choose a decision and enter its rationale.")
        else:
            request(
                "POST", "/decisions", body={**query, "decision": selection, "reason": rationale}
            )
            st.success("Decision recorded.")
    notes = [
        a["data"]
        for a in request("GET", f"/experiments/{candidate}/report")["annotations"]
        if a["kind"] == "decision"
    ]
    if notes:
        with st.expander("Recorded decisions"):
            st.json(notes)


def review_form(rid: str, tid: str):
    reviewer = st.text_input("Reviewer identifier", max_chars=100)
    identity = (rid, tid, reviewer)
    if st.button("Open blind assignment", disabled=not reviewer.strip()):
        form = request("POST", f"/experiments/{rid}/tasks/{tid}/blind", body={"reviewer": reviewer})
        st.session_state.assignment = (identity, form)
    stored = st.session_state.get("assignment")
    if not stored or stored[0] != identity:
        return
    form = stored[1]
    if form["submitted"]:
        st.info("A review has been recorded for this assignment.")
        return
    st.subheader("Prompt")
    st.text(form["prompt"])
    with st.expander("Reference answer"):
        st.text(form["reference"])
    with st.form(f"review_{form['token']}"):
        assessments: Data = {"A": [], "B": []}
        for side, col in zip(("A", "B"), st.columns(2), strict=True):
            with col:
                st.subheader(f"Response {side}")
                st.code(form[side], language=None, wrap_lines=True)
                for c in form["criteria"]:
                    cid = c["id"]
                    st.text(c["description"])
                    st.caption(
                        " · ".join(
                            f"{level} = {anchor}" for level, anchor in sorted(c["anchors"].items())
                        )
                    )
                    key = f"{form['token']}_{side}_{cid}"
                    value = st.selectbox(f"Score · {side} / {cid}", (0, 1, 2), index=None, key=key)
                    quote = st.text_area(
                        f"Verbatim evidence · {side} / {cid}", key=key + "_q", max_chars=4000
                    )
                    note = st.text_input(
                        f"Criterion rationale · {side} / {cid}", key=key + "_r", max_chars=4000
                    )
                    if value is not None:
                        assessments[side].append(
                            {"criterion_id": cid, "score": value, "quote": quote, "rationale": note}
                        )
        pref = st.selectbox("Preference", ("A", "B", "tie", "insufficient"), index=None)
        rationale = st.text_area("Preference rationale", max_chars=4000)
        improvement = st.text_area("Actionable improvement", max_chars=4000)
        save = st.form_submit_button("Submit review")
    if save:
        if not pref or not rationale.strip() or not improvement.strip():
            st.error("Choose a preference and provide a rationale and improvement.")
            return
        request(
            "POST",
            f"/reviews/{form['token']}",
            body={
                "assessments": assessments,
                "preference": pref,
                "uncertain": pref == "insufficient",
                "rationale": rationale,
                "improvement": improvement,
            },
        )
        form["submitted"] = True
        st.success("Review recorded.")


def human(report: Data):
    st.title("Human review")
    mode = st.radio("Review workflow", ("Blind assessment", "Adjudication"), horizontal=True)
    tid = st.selectbox("Task for review", [t["id"] for t in report["tasks"]])
    rid = report["id"]
    if mode == "Blind assessment":
        review_form(rid, tid)
        return
    st.caption(report["agreement"]["note"])
    if report["agreement"]["pairs"]:
        with st.expander("Reviewer agreement"):
            st.json(report["agreement"])
    reviews = [r for r in report["reviews"] if r["task_id"] == tid]
    if not reviews:
        st.info("This task has no submitted human reviews.")
        return
    st.dataframe(
        [
            {
                "Reviewer": r["reviewer"],
                "Canonical preference": r["preference"],
                "Rationale": r["rationale"],
            }
            for r in reviews
        ],
        hide_index=True,
        width="stretch",
    )
    with st.expander("Criterion annotations"):
        st.json(reviews)
    names = [r["reviewer"] for r in reviews if not r["uncertain"]]
    if not names:
        st.info("Adjudication needs a reviewer with a sufficiently certain assessment.")
        return
    with st.form("resolve"):
        selected = st.selectbox("Select review", names)
        reason = st.text_area("Adjudication rationale")
        save = st.form_submit_button("Record adjudication")
    if save and reason.strip():
        result = request(
            "POST",
            f"/experiments/{rid}/tasks/{tid}/resolve",
            body={"reviewer": selected, "reason": reason},
        )
        st.success("Adjudication recorded.")
        st.json(result["pair"])
    elif save:
        st.error("Enter an adjudication rationale.")


def rubric_studio():
    st.title("Rubric studio")
    catalog = request("GET", "/rubrics")
    choices = {f"{r['name']} v{r['version']}": r for r in catalog}
    source = st.selectbox("Edit a saved rubric or start a new one", ["New rubric", *choices])
    original: Data = {
        "name": "claim-support",
        "version": 1,
        "criteria": [
            {
                "id": "grounding",
                "description": "The response identifies the supporting source.",
                "kind": "binary",
                "maximum": 1,
                "weight": 1.0,
                "anchors": {
                    "0": "No supporting source identified",
                    "1": "Supporting source identified",
                },
            }
        ],
    }
    if source in choices:
        row = choices[source]
        original = request("GET", f"/rubrics/{row['name']}/{row['version']}")
        st.download_button("Export saved rubric", json.dumps(original, indent=2), f"{source}.json")
        compare = st.selectbox(
            "Compare with another version",
            ["Select a version", *(k for k in choices if k != source)],
        )
        if compare in choices:
            other = choices[compare]
            left, right = st.columns(2)
            left.json(original)
            right.json(request("GET", f"/rubrics/{other['name']}/{other['version']}"))
    draft = dict(original)
    if source in choices:
        draft["version"] = max(r["version"] for r in catalog if r["name"] == original["name"]) + 1
    st.caption(
        "Paste a JSON rubric to import it. Save edits under a new version or use a new name to duplicate."
    )
    data = st.text_area(
        "Rubric JSON",
        json.dumps(draft, indent=2),
        height=300,
        key=f"definition_{source}",
        max_chars=128000,
    )
    preview = st.button("Validate and preview")
    save = st.button("Save rubric version")
    if preview or save:
        try:
            obj = json.loads(data)
        except ValueError:
            st.error("Enter a valid JSON object.")
        else:
            validated = request("POST", "/rubrics" if save else "/rubrics/validate", body=obj)
            st.success("Rubric version saved." if save else "Rubric validated.")
            st.json(validated)
    if source not in choices:
        return
    runs = request("GET", "/experiments")
    complete = [r["id"] for r in runs if r["status"] == "complete"]
    if not complete:
        st.info("Complete an experiment to rate a stored response.")
        return
    st.subheader("Rate an observed response")
    rid = st.selectbox("Experiment to rate", complete)
    results = request("GET", f"/experiments/{rid}/results")
    responses = {(r["task_id"], r["side"]): r for r in results if r["generation"]["status"] == "ok"}
    if not responses:
        st.info("This experiment has no successful responses.")
        return
    tid, side = st.selectbox(
        "Task and response", list(responses), format_func=lambda pair: " / ".join(pair)
    )
    st.text(responses[(tid, side)]["generation"]["text"])
    with st.form(f"rate_{source}_{rid}_{tid}_{side}", clear_on_submit=True):
        reviewer = st.text_input("Reviewer identifier", max_chars=100)
        ratings = {}
        for criterion in original["criteria"]:
            cid = criterion["id"]
            st.write(criterion["description"])
            st.caption(" · ".join(f"{k} = {v}" for k, v in criterion["anchors"].items()))
            if criterion["kind"] == "numeric":
                value = st.number_input(
                    f"{cid} score", min_value=0.0, max_value=float(criterion["maximum"]), value=None
                )
            else:
                value = st.selectbox(
                    f"{cid} score", list(range(criterion["maximum"] + 1)), index=None
                )
            quote = st.text_input(f"{cid} evidence quote", max_chars=2000)
            ratings[cid] = {"score": value, "evidence": quote or None}
        apply = st.form_submit_button("Record rubric rating")
    if apply:
        saved = request(
            "POST",
            f"/experiments/{rid}/responses/{tid}/{side}/rubrics/{original['name']}/{original['version']}",
            body={"reviewer": reviewer, "ratings": ratings},
        )
        st.success("Rating recorded.")
        st.json(saved)


def benchmark_labs():
    st.title("Benchmark labs")
    labs = {task["id"]: task for task in request("GET", "/labs")}
    slug = st.selectbox("Benchmark", list(labs))
    task = labs[slug]
    st.caption(task["domain"])
    st.text(task["prompt"])
    for filename in task["assets"]:
        asset = request("GET", f"/labs/{slug}/assets/{filename}", download=True)
        if filename == "dispatch.svg":
            st.image(asset.decode("utf-8"), caption="Dispatch board")
        elif filename == "bulletins.json":
            for entry in json.loads(asset):
                st.text(f"{entry['id']} · {entry['issued']} · {entry['issuer']}")
                st.text(entry["text"])
    with st.form(f"lab_{slug}"):
        candidate = st.text_area("Candidate response (JSON)", max_chars=8192)
        grade = st.form_submit_button("Grade response")
    if grade:
        result = request("POST", f"/labs/{slug}/grade", body={"response": candidate})
        if result["passed"]:
            st.success("All checks passed.")
        else:
            st.warning("One or more checks failed.")
        st.dataframe(result["checks"], hide_index=True, width="stretch")


def exports(report: Data):
    st.title("Reports")
    st.caption(
        "Download the recorded experiment, its criterion-level evidence and its configuration."
    )
    rid = report["id"]
    for col, (fmt, label, mime) in zip(
        st.columns(4),
        (
            ("md", "Evaluation report", "text/markdown"),
            ("json", "Experiment JSON", "application/json"),
            ("csv", "Response CSV", "text/csv"),
            ("html", "HTML report", "text/html"),
        ),
        strict=True,
    ):
        data = request(
            "GET",
            f"/experiments/{rid}/export/{fmt}",
            params={"basis": report.get("basis", "recorded")},
            download=True,
        )
        col.download_button(label, data, f"evalforge-{rid}.{fmt}", mime=mime)
    st.download_button(
        "Experiment configuration",
        json.dumps(report["config"], indent=2),
        "configuration.json",
        "application/json",
    )
    path = DOCS / "DATASET_CARD.md"
    if path.is_file():
        with st.expander("Dataset documentation"):
            st.markdown(path.read_text())
    else:
        st.info("The dataset card is available in docs/DATASET_CARD.md in the source repository.")
    with st.expander("Recorded provenance"):
        st.json(report["provenance"])


def main():
    st.set_page_config(
        page_title="EvalForge",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={"Get help": None, "Report a bug": None, "About": None},
    )
    st.markdown(STYLE, unsafe_allow_html=True)
    if not st.session_state.get("access_token"):
        st.title("Open EvalForge")
        st.write("Enter the owner token from the API host to access stored experiments.")
        st.code("uv run python -m app.cli token", language="bash")
        with st.form("owner_login", clear_on_submit=True):
            token = st.text_input("Owner token", type="password", max_chars=256)
            submitted = st.form_submit_button("Open workspace", type="primary")
        if submitted and token:
            st.session_state["access_token"] = token
            try:
                request("GET", "/experiments")
            except RuntimeError as exc:
                del st.session_state["access_token"]
                st.error(str(exc))
            else:
                st.rerun()
        return
    st.sidebar.title("EvalForge")
    section = st.sidebar.radio("Workspace", PAGES)
    if st.sidebar.button("Lock workspace"):
        st.session_state.clear()
        st.rerun()
    if section == "Rubric studio":
        rubric_studio()
        return
    if section == "Benchmark labs":
        benchmark_labs()
        return
    runs = request("GET", "/experiments")
    if not runs:
        st.title("Experiments")
        st.info(
            "No stored experiments. Run the offline development comparison to inspect its evidence."
        )
        if st.button("Run offline demonstration", type="primary"):
            with st.spinner("Evaluating fixture responses…"):
                created = request("POST", "/experiments", body={})
                request("POST", f"/experiments/{created['id']}/execute")
            st.rerun()
        return
    ids = [r["id"] for r in runs]
    rid = st.sidebar.selectbox("Experiment", ids, format_func=lambda ident: ident[:8])
    basis = (
        "recorded"
        if section == "Human review"
        else st.sidebar.selectbox("Assessment basis", list(BASES), format_func=BASES.__getitem__)
    )
    with st.spinner("Loading recorded evidence…"):
        report = request("GET", f"/experiments/{rid}/report", params={"basis": basis})
    status = report["status"]
    if status == "failed":
        st.error(report.get("error") or "Experiment execution failed.")
        st.caption("Only responses persisted before the failure are available.")
    elif status == "running":
        st.info("Experiment execution is in progress. Refresh to load newly stored results.")
        st.button("Refresh results")
    elif status == "created":
        st.info("This experiment is configured and awaits execution.")
        if all(report["config"][key]["provider"] == "fixture" for key in ("a", "b")) and st.button(
            "Execute fixture experiment"
        ):
            with st.spinner("Evaluating fixture responses…"):
                request("POST", f"/experiments/{rid}/execute")
            st.rerun()
    if section != "Human review":
        st.sidebar.caption(
            f"{report['config']['split'].capitalize()} split · {report['status'].capitalize()}"
        )
    if section == "Overview":
        overview(report)
    elif section == "Model comparison":
        comparison(report)
    elif section == "Task inspection":
        inspection(report)
    elif section == "Failure analysis":
        failures(report)
    elif section == "Regression analysis":
        regress(report, runs)
    elif section == "Human review":
        human(report)
    else:
        exports(report)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        st.error(str(exc))
