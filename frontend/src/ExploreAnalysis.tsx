import { useCallback, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, apiBlob, assetBase, getReport, getRuns } from "./data";
import {
  download,
  Filter,
  Head,
  Json,
  Load,
  message,
  Pill,
  unique,
  useLoad,
} from "./exploreShared";
import type {
  Basis,
  Comparison,
  Row,
  Run,
  Side,
  Snapshot,
} from "./exploreShared";

export function failureObservations(r: Row) {
  const events: {
    kind: string;
    criterion: string;
    description: string;
    evidence: string;
  }[] = [];
  if (
    r.evaluation.status === "provider_error" ||
    r.generation.status === "error"
  )
    events.push({
      kind: "Provider error",
      criterion: "generation",
      description:
        r.generation.error || "Provider did not return a scored response",
      evidence: "",
    });
  if (r.evaluation.status === "invalid")
    events.push({
      kind: "Invalid output",
      criterion: "generation",
      description: "Response failed output validation",
      evidence: r.generation.text || "",
    });
  if (
    r.evaluation.status === "evaluation_error" &&
    !r.evaluation.criteria?.some((c) => c.status === "error")
  )
    events.push({
      kind: "Infrastructure / verifier error",
      criterion: "grading",
      description: "Evaluation could not be completed",
      evidence: "",
    });
  for (const c of r.evaluation.criteria ?? []) {
    if (["pass", "scored"].includes(c.status)) continue;
    const check = r.checks.find((k) => k.criterion_id === c.criterion_id);
    const kind =
      c.status === "pending"
        ? "Pending human review"
        : c.status === "error"
          ? "Infrastructure / verifier error"
          : c.status === "fail" &&
              /invalid JSON|root must|duplicate field/i.test(
                check?.observed ?? "",
              )
            ? "Invalid output"
            : c.status === "partial"
              ? "Partial credit"
              : c.status === "fail"
                ? "Model failure"
                : "Unresolved";
    events.push({
      kind,
      criterion: c.criterion_id,
      description: c.expected,
      evidence: check?.observed || c.evidence || "Awaiting evidence",
    });
  }
  return events;
}
export function Diagnostics({ report }: { report: Snapshot }) {
  const [q, search] = useState(""),
    [kind, setKind] = useState(""),
    [side, setSide] = useState(""),
    [category, setCat] = useState(""),
    [criterion, setCrit] = useState("");
  const all = report.rows.flatMap((r) =>
    failureObservations(r).map((f) => ({ ...f, row: r })),
  );
  const visible = all.filter(
    (f) =>
      (!kind || kind === f.kind) &&
      (!side || side === f.row.side) &&
      (!category || category === f.row.category) &&
      (!criterion || criterion === f.criterion) &&
      [f.row.task_id, f.criterion, f.description, f.evidence]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  return (
    <section className="explore">
      <Head
        title="Failure analysis"
        sub="Inspect failed checks, pending judgments and execution errors for the selected experiment."
      />
      <div className="explore-bar">
        <label>
          Search evidence
          <input
            type="search"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <Filter
          label="Outcome"
          items={unique(all.map((f) => f.kind))}
          value={kind}
          onChange={setKind}
        />
        <Filter
          label="Candidate"
          items={["A", "B"]}
          value={side}
          onChange={setSide}
        />
        <Filter
          label="Category"
          items={unique(all.map((f) => f.row.category))}
          value={category}
          onChange={setCat}
        />
        <Filter
          label="Criterion"
          items={unique(all.map((f) => f.criterion))}
          value={criterion}
          onChange={setCrit}
        />
      </div>
      <p>{visible.length} observations</p>
      {visible.map((f, i) => (
        <details className="panel" key={i}>
          <summary>
            <Pill>{f.kind}</Pill> {f.row.task_id} · {f.row.side} · {f.criterion}
          </summary>
          <h3>{f.description}</h3>
          <pre>{f.evidence}</pre>
          <p>Observed response</p>
          <pre>{f.row.generation.text ?? "No response received."}</pre>
          <p>
            {report.tasks
              .find((t) => t.id === f.row.task_id)
              ?.common_mistakes.join(" ")}
          </p>
          <Link to={"/datasets?task=" + encodeURIComponent(f.row.task_id)}>
            Inspect task
          </Link>
        </details>
      ))}
    </section>
  );
}
export function Controls({ report }: { report: Snapshot }) {
  const [query, route] = useSearchParams();
  const task = query.get("task") || "";
  const [status, filter] = useState(""),
    [group, setGroup] = useState("");
  const c = report.controls;
  const cases = c.cases.filter(
    (x) =>
      (!status || x.status === status) &&
      (!group || x.control === group) &&
      (!task || task === x.task_id),
  );
  const matched = (kind: string) =>
    c.cases.filter((x) => x.control === kind && x.status === "match").length;
  return (
    <section className="explore">
      <Head
        title="Verifier controls"
        sub="Recorded outcomes for known-good and deliberately incorrect answers in this experiment."
      />
      <div className="explore-stats">
        {Object.entries({
          "References accepted": matched("reference"),
          "Alternatives accepted": matched("alternative"),
          "Incorrect controls rejected": matched("adversary"),
          "False accepts": c.false_positives,
          "False rejects": c.false_negatives,
          "Manual controls": c.manual_cases,
          "Verifier errors": c.errors,
        }).map(([k, v]) => (
          <article key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
          </article>
        ))}
      </div>
      <p>
        These counts describe the bundled examples. Manual cases await semantic
        review.
      </p>
      <div className="explore-bar">
        <Filter
          label="Control type"
          items={unique(c.cases.map((x) => x.control))}
          value={group}
          onChange={setGroup}
        />
        <Filter
          label="Task"
          items={unique(c.cases.map((x) => x.task_id))}
          value={task}
          onChange={(value) => route(value ? { task: value } : {})}
        />
        <Filter
          label="Outcome"
          items={unique(c.cases.map((x) => x.status))}
          value={status}
          onChange={filter}
        />
      </div>
      {cases.map((x, i) => (
        <details className="panel" key={i}>
          <summary>
            <Pill>{x.status}</Pill> {x.task_id} · {x.control}
          </summary>
          <p>
            Expected {x.expected} · observed {x.observed} ·{" "}
            {x.criterion_id || "all objective criteria"}
          </p>
          <pre>{x.response}</pre>
          {x.results.map((k) => (
            <p key={k.criterion_id}>
              <strong>{k.criterion_id}</strong> · {k.status} · {k.observed}
            </p>
          ))}
        </details>
      ))}
      {!cases.length && <p>No matching control cases.</p>}
    </section>
  );
}
export function Reports({ report, demo }: { report: Snapshot; demo: boolean }) {
  const [basis, change] = useState<Basis>("recorded"),
    [error, say] = useState("");
  const loader = useCallback(
    async (signal: AbortSignal) =>
      basis === "recorded"
        ? report
        : ((await getReport(
            report.id,
            demo,
            signal,
            basis,
          )) as unknown as Snapshot),
    [basis, report, demo],
  );
  const state = useLoad(report.id + basis, loader);
  async function save(fmt: string) {
    try {
      say("");
      let blob: Blob;
      if (demo) {
        const res = await fetch(assetBase + report.config.split + "." + fmt);
        if (!res.ok) throw new Error("Report download failed");
        blob = await res.blob();
      } else
        blob = await apiBlob(
          "/experiments/" + report.id + "/export/" + fmt + "?basis=" + basis,
        );
      download(blob, "evalforge-" + report.id + "." + fmt);
    } catch (e) {
      say(message(e));
    }
  }
  return (
    <section className="explore">
      <Head
        title="Reports"
        sub="Preview recorded evaluation evidence and export the selected assessment."
      />
      <div className="panel">
        <Pill>{report.config.split}</Pill>
        <h2>{report.config.name}</h2>
        <code>{report.id}</code>
        <p>
          {report.provenance.mode} · {new Date(report.created).toLocaleString()}
        </p>
        <label>
          Assessment basis
          <select
            value={basis}
            onChange={(e) => change(e.target.value as Basis)}
          >
            <option>recorded</option>
            {!demo && (
              <>
                <option>adjudicated</option>
                <option>judge</option>
              </>
            )}
          </select>
        </label>
        <Load state={state}>
          {(d) => (
            <>
              <p>
                {d.tasks.length} tasks · {d.rows.length} response records ·{" "}
                {d.rows.filter((x) => x.evaluation.success === null).length}{" "}
                unresolved outcomes
              </p>
              <details>
                <summary>Metrics and provenance</summary>
                <Json
                  value={{ metrics: d.metrics, provenance: d.provenance }}
                />
              </details>
              <h3>Downloads</h3>
              <div className="explore-actions">
                {["json", "csv", "md", "html"].map((fmt) => (
                  <button key={fmt} onClick={() => void save(fmt)}>
                    {fmt.toUpperCase()}
                  </button>
                ))}
              </div>
            </>
          )}
        </Load>
        {error && <p role="alert">{error}</p>}
      </div>
      <p>
        Scripted fixtures measure verifier behavior on the included tasks. They
        do not estimate live model performance.
      </p>
    </section>
  );
}
function Changes({
  comparison,
  left,
  right,
  ls,
  rs,
}: {
  comparison: Comparison;
  left: Snapshot;
  right: Snapshot;
  ls: Side;
  rs: Side;
}) {
  const groups = [
    ["Improved", comparison.improved],
    ["Regressed", comparison.regressed],
    ["Unchanged", comparison.unchanged],
    ["Inconclusive", comparison.excluded],
  ] as const;
  return (
    <>
      <div className="explore-stats">
        {groups.map(([k, v]) => (
          <article key={k}>
            <small>{k}</small>
            <strong>{v.length}</strong>
          </article>
        ))}
      </div>
      <p>
        {comparison.denominator} paired outcomes · success-rate difference{" "}
        {comparison.delta == null
          ? "undefined"
          : (comparison.delta * 100).toFixed(1) + " percentage points"}
      </p>
      {groups
        .filter(([, v]) => v.length)
        .map(([label, tasks]) => (
          <section className="panel" key={label}>
            <h2>{label}</h2>
            {tasks.map((id) => {
              const a = left.rows.find(
                  (r) => r.task_id === id && r.side === ls,
                ),
                b = right.rows.find((r) => r.task_id === id && r.side === rs);
              const changes = (b?.evaluation.criteria || []).flatMap((c) => {
                const before = a?.evaluation.criteria.find(
                  (k) => k.criterion_id === c.criterion_id,
                )?.status;
                return before !== c.status
                  ? [
                      {
                        id: c.criterion_id,
                        before: before ?? "missing",
                        after: c.status,
                        evidence: c.evidence,
                      },
                    ]
                  : [];
              });
              return (
                <details key={id}>
                  <summary>{id}</summary>
                  {changes.length ? (
                    <Json value={changes} />
                  ) : (
                    <p>No changed criterion status recorded.</p>
                  )}
                  <Link to={"/datasets?task=" + encodeURIComponent(id)}>
                    Inspect task
                  </Link>
                </details>
              );
            })}
          </section>
        ))}
    </>
  );
}
export function Regression({
  report,
  demo,
}: {
  report: Snapshot;
  demo: boolean;
}) {
  const [baseline, base] = useState(report.id),
    [leftSide, ls] = useState<Side>("A"),
    [rightSide, rs] = useState<Side>("B"),
    [basis, by] = useState<Basis>("recorded"),
    [choice, choose] = useState("defer"),
    [reason, why] = useState(""),
    [notice, say] = useState(""),
    [rev, refresh] = useState(0),
    [saving, busy] = useState(false);
  const list = useCallback(
    async (signal: AbortSignal) =>
      (await getRuns(demo, signal)) as unknown as Run[],
    [demo],
  );
  const runs = useLoad("reg-runs" + demo, list);
  const loader = useCallback(
    async (signal: AbortSignal) => {
      if (demo) {
        if (!report.metrics.paired)
          throw new Error("Snapshot does not include paired outcomes.");
        return { result: report.metrics.paired, left: report, right: report };
      }
      const query = new URLSearchParams({
        baseline,
        candidate: report.id,
        base_side: leftSide,
        cand_side: rightSide,
        basis,
      });
      const [result, left, right] = await Promise.all([
        api<Comparison>("/regression?" + query, undefined, signal),
        getReport(baseline, false, signal, basis),
        getReport(report.id, false, signal, basis),
      ]);
      return {
        result,
        left: left as unknown as Snapshot,
        right: right as unknown as Snapshot,
      };
    },
    [baseline, report, leftSide, rightSide, basis, demo],
  );
  const comparison = useLoad(
    [baseline, report.id, leftSide, rightSide, basis, rev].join("/"),
    loader,
  );
  async function record() {
    try {
      busy(true);
      say("");
      await api("/decisions", {
        baseline,
        candidate: report.id,
        base_side: leftSide,
        cand_side: rightSide,
        basis,
        decision: choice,
        reason: reason.trim(),
      });
      refresh((v) => v + 1);
      why("");
      say("Decision recorded.");
    } catch (e) {
      say(message(e));
    } finally {
      busy(false);
    }
  }
  return (
    <section className="explore">
      <Head
        title="Regression analysis"
        sub="Compare matched task outcomes. Missing outcomes are counted as inconclusive."
      />
      <p>Candidate experiment · {report.config.name}</p>
      {demo ? (
        <p>Recorded A → B comparison within the selected fixture run.</p>
      ) : (
        <Load state={runs}>
          {(list) => (
            <div className="explore-bar">
              <label>
                Baseline experiment
                <select value={baseline} onChange={(e) => base(e.target.value)}>
                  {list
                    .filter((r) => r.status === "complete")
                    .map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.config.name} · {r.id.slice(0, 8)}
                      </option>
                    ))}
                </select>
              </label>
              <label>
                Baseline side
                <select
                  value={leftSide}
                  onChange={(e) => ls(e.target.value as Side)}
                >
                  <option>A</option>
                  <option>B</option>
                </select>
              </label>
              <label>
                Candidate side
                <select
                  value={rightSide}
                  onChange={(e) => rs(e.target.value as Side)}
                >
                  <option>A</option>
                  <option>B</option>
                </select>
              </label>
              <label>
                Basis
                <select
                  value={basis}
                  onChange={(e) => by(e.target.value as Basis)}
                >
                  <option>recorded</option>
                  <option>adjudicated</option>
                  <option>judge</option>
                </select>
              </label>
            </div>
          )}
        </Load>
      )}
      <Load state={comparison}>
        {({ result, left, right }) => (
          <>
            <Changes
              comparison={result}
              left={left}
              right={right}
              ls={leftSide}
              rs={rightSide}
            />
            {!demo && (
              <form
                className="panel"
                onSubmit={(e) => {
                  e.preventDefault();
                  void record();
                }}
              >
                <h2>Record a decision</h2>
                <label>
                  Disposition
                  <select
                    value={choice}
                    onChange={(e) => choose(e.target.value)}
                  >
                    <option>retain</option>
                    <option>reject</option>
                    <option>defer</option>
                  </select>
                </label>
                <label>
                  Rationale
                  <textarea
                    required
                    maxLength={4000}
                    value={reason}
                    onChange={(e) => why(e.target.value)}
                  />
                </label>
                <button disabled={saving || !reason.trim()}>
                  Save decision
                </button>
              </form>
            )}
            <details className="panel">
              <summary>Decision history</summary>
              {right.annotations?.some((a) => a.kind === "decision") ? (
                <Json
                  value={right.annotations.filter((a) => a.kind === "decision")}
                />
              ) : (
                <p>No decisions recorded.</p>
              )}
            </details>
          </>
        )}
      </Load>
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}
