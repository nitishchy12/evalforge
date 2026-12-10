import { lazy, Suspense, useCallback, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, getReport, getRuns } from "./data";
import {
  Filter,
  Head,
  Json,
  Load,
  Pill,
  message,
  unique,
  useLoad,
} from "./exploreShared";
import type { Run, Snapshot, Task } from "./exploreShared";
import { Controls, Diagnostics, Regression, Reports } from "./ExploreAnalysis";
import Labs from "./ExploreLabs";
import "./explore.css";
const CodeEditor = lazy(() => import("./CodeEditor"));

type Props = {
  page: string;
  runId: string;
  demo: boolean;
  onRun: (id: string) => void;
};
export default function Explore(props: Props) {
  const { page, runId, demo } = props;
  if (page === "experiments") return <Experiments {...props} />;
  if (page === "labs") return <Labs demo={demo} />;
  if (page === "datasets") return <Datasets demo={demo} />;
  return runId ? (
    <ReportPage key={runId + page + demo} {...props} />
  ) : (
    <p>Select an experiment to inspect its evidence.</p>
  );
}
function ReportPage({ page, runId, demo }: Props) {
  const loader = useCallback(
    async (signal: AbortSignal) =>
      (await getReport(runId, demo, signal)) as unknown as Snapshot,
    [runId, demo],
  );
  const state = useLoad(runId + demo, loader);
  return (
    <Load state={state}>
      {(report) =>
        page === "reports" ? (
          <Reports report={report} demo={demo} />
        ) : page === "failures" ? (
          <Diagnostics report={report} />
        ) : page === "regression" ? (
          <Regression report={report} demo={demo} />
        ) : (
          <Controls report={report} />
        )
      }
    </Load>
  );
}
function Experiments({ demo, onRun, runId }: Props) {
  const [rev, refresh] = useState(0);
  const loader = useCallback(
    async (signal: AbortSignal) =>
      (await getRuns(demo, signal)) as unknown as Run[],
    [demo],
  );
  const state = useLoad("runs" + demo + rev, loader);
  const [q, setQ] = useState(""),
    [filter, setFilter] = useState(""),
    [split, setSplit] = useState(""),
    [sort, setSort] = useState("Newest first"),
    [index, setIndex] = useState(0);
  const [name, setName] = useState("Offline comparison"),
    [newSplit, setNewSplit] = useState("development"),
    [busy, working] = useState(false),
    [notice, say] = useState("");
  async function create() {
    working(true);
    say("");
    try {
      const obj = await api<Run>("/experiments", {
        name: name.trim(),
        split: newSplit,
      });
      refresh((r) => r + 1);
      onRun(obj.id);
      say("Created " + obj.id + " · choose Execute fixture to evaluate it.");
    } catch (e) {
      say(message(e));
    } finally {
      working(false);
    }
  }
  async function execute(id: string) {
    working(true);
    say("Executing fixture…");
    try {
      await api("/experiments/" + encodeURIComponent(id) + "/execute", {});
      onRun(id);
      refresh((r) => r + 1);
      say("Execution complete.");
    } catch (e) {
      say(message(e));
    } finally {
      working(false);
    }
  }
  return (
    <section className="explore">
      <Head
        title="Experiments"
        sub="Inspect the configuration and provenance of recorded evaluations."
      />
      {!demo && (
        <details className="panel">
          <summary>Create offline experiment</summary>
          <form
            className="explore-bar"
            onSubmit={(e) => {
              e.preventDefault();
              void create();
            }}
          >
            <label>
              Name
              <input
                required
                maxLength={120}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label>
              Dataset split
              <select
                value={newSplit}
                onChange={(e) => setNewSplit(e.target.value)}
              >
                <option>development</option>
                <option>heldout</option>
              </select>
            </label>
            <button disabled={busy || !name.trim()}>Create fixture run</button>
          </form>
        </details>
      )}
      {notice && <p role="status">{notice}</p>}
      <Load state={state}>
        {(runs) => {
          const filtered = runs
            .filter(
              (r) =>
                (!filter || r.status === filter) &&
                (!split || r.config.split === split) &&
                [r.id, r.config.name, r.config.a.model, r.config.b.model]
                  .join(" ")
                  .toLowerCase()
                  .includes(q.toLowerCase()),
            )
            .sort((a, b) =>
              sort === "Name"
                ? a.config.name.localeCompare(b.config.name)
                : sort === "Newest first"
                  ? b.created.localeCompare(a.created)
                  : a.created.localeCompare(b.created),
            );
          const last = Math.max(0, Math.ceil(filtered.length / 10) - 1),
            i = Math.min(index, last);
          return (
            <>
              <div className="explore-bar">
                <label>
                  Search experiments
                  <input
                    type="search"
                    value={q}
                    onChange={(e) => {
                      setQ(e.target.value);
                      setIndex(0);
                    }}
                  />
                </label>
                <Filter
                  label="Status"
                  value={filter}
                  items={unique(runs.map((r) => r.status))}
                  onChange={setFilter}
                />
                <Filter
                  label="Split"
                  value={split}
                  items={unique(runs.map((r) => r.config.split))}
                  onChange={setSplit}
                />
                <label>
                  Sort
                  <select
                    value={sort}
                    onChange={(e) => setSort(e.target.value)}
                  >
                    {["Newest first", "Oldest first", "Name"].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                </label>
              </div>
              <p>
                {filtered.length} experiment{filtered.length !== 1 ? "s" : ""}
              </p>
              {filtered.slice(i * 10, i * 10 + 10).map((r) => (
                <article className="panel run-record" key={r.id}>
                  <div>
                    <Pill>{r.status}</Pill> <Pill>{r.config.split}</Pill>
                    <h2>{r.config.name}</h2>
                    <code>{r.id}</code>
                    <p>
                      {r.config.a.model} / {r.config.b.model} ·{" "}
                      {r.provenance?.mode || r.config.a.provider}
                    </p>
                    <small>
                      {new Date(r.created).toLocaleString()} · Dataset{" "}
                      {r.provenance?.dataset_version || "unspecified"}
                    </small>
                  </div>
                  <div className="explore-actions">
                    {!demo &&
                      r.status === "created" &&
                      r.config.a.provider === "fixture" &&
                      r.config.b.provider === "fixture" && (
                        <button
                          disabled={busy}
                          onClick={() => void execute(r.id)}
                        >
                          Execute fixture
                        </button>
                      )}
                    {r.status === "complete" && (
                      <Link to="/reports" onClick={() => onRun(r.id)}>
                        Open report
                      </Link>
                    )}
                    {r.id === runId && <span>Selected</span>}
                  </div>
                </article>
              ))}
              {!filtered.length && <p>No experiments match these filters.</p>}
              {filtered.length > 10 && (
                <div className="explore-bar">
                  <button disabled={!i} onClick={() => setIndex(i - 1)}>
                    Previous
                  </button>
                  <span>
                    Page {i + 1} of {last + 1}
                  </span>
                  <button disabled={i === last} onClick={() => setIndex(i + 1)}>
                    Next
                  </button>
                </div>
              )}
            </>
          );
        }}
      </Load>
    </section>
  );
}
function Datasets({ demo }: { demo: boolean }) {
  const [params, set] = useSearchParams(),
    [query, search] = useState(""),
    [domain, select] = useState(""),
    [split, splitBy] = useState("");
  const loader = useCallback(
    async (signal: AbortSignal) => {
      if (demo) {
        const runs = (await getRuns(true, signal)) as unknown as Run[];
        const reports = (await Promise.all(
          runs.map((r) => getReport(r.id, true, signal)),
        )) as unknown as Snapshot[];
        return reports.flatMap((r) => r.tasks);
      }
      return (
        await Promise.all(
          ["development", "heldout"].map((s) =>
            api<Task[]>("/tasks?split=" + s, undefined, signal),
          ),
        )
      ).flat();
    },
    [demo],
  );
  const state = useLoad("tasks" + demo, loader);
  return (
    <section className="explore">
      <Head
        title="Benchmark explorer"
        sub="Browse task contracts, scoring criteria and reference controls across both dataset splits."
      />
      <Load state={state}>
        {(all) => {
          const selected = all.find((t) => t.id === params.get("task"));
          const tasks = all.filter(
            (t) =>
              (!domain || domain === t.category) &&
              (!split || split === t.split) &&
              [t.id, t.prompt, t.family]
                .join(" ")
                .toLowerCase()
                .includes(query.toLowerCase()),
          );
          if (selected)
            return (
              <>
                <button onClick={() => set({})}>← All tasks</button>
                <article className="panel">
                  <Pill>{selected.category}</Pill> <Pill>{selected.split}</Pill>
                  <h2>{selected.id}</h2>
                  <p>
                    {selected.family} · {selected.difficulty} · v
                    {selected.version}
                  </p>
                  <h3>Task specification</h3>
                  <p className="preserve">{selected.prompt}</p>
                  {(
                    [
                      ["Requirements", selected.requests],
                      ["Constraints", selected.constraints],
                      ["Expected behavior", selected.expectations],
                      ["Common mistakes", selected.common_mistakes],
                    ] as const
                  ).map(([k, v]) => (
                    <section key={k}>
                      <h3>{k}</h3>
                      <ul>
                        {v.map((t) => (
                          <li key={t}>{t}</li>
                        ))}
                      </ul>
                    </section>
                  ))}
                  <h3>Grading criteria</h3>
                  {selected.criteria.map((c) => (
                    <p key={c.id}>
                      <strong>{c.id}</strong> · {c.description}{" "}
                      <small>
                        {c.kind} · weight {c.weight}
                        {c.critical ? " · critical" : ""}
                      </small>
                    </p>
                  ))}
                  <ReferenceAnswers key={selected.id} task={selected} />
                  <details>
                    <summary>
                      Incorrect controls ({selected.adversaries.length})
                    </summary>
                    <Json value={selected.adversaries} />
                  </details>
                  <p>
                    Source provenance ·{" "}
                    {selected.sources?.join(", ") || "Bundled original fixture"}
                  </p>
                  <Link
                    to={"/controls?task=" + encodeURIComponent(selected.id)}
                  >
                    View this task’s verifier controls in the selected
                    experiment
                  </Link>
                </article>
              </>
            );
          return (
            <>
              <div className="explore-bar">
                <label>
                  Search tasks
                  <input
                    type="search"
                    value={query}
                    onChange={(e) => search(e.target.value)}
                  />
                </label>
                <Filter
                  label="Category"
                  items={unique(all.map((t) => t.category))}
                  value={domain}
                  onChange={select}
                />
                <Filter
                  label="Split"
                  items={unique(all.map((t) => t.split))}
                  value={split}
                  onChange={splitBy}
                />
              </div>
              <p>{tasks.length} matching tasks</p>
              <div className="explore-grid">
                {tasks.map((t) => (
                  <article className="panel" key={t.id}>
                    <Pill>{t.category}</Pill>
                    <h2>
                      <Link to={"/datasets?task=" + encodeURIComponent(t.id)}>
                        {t.id}
                      </Link>
                    </h2>
                    <p>
                      {t.prompt.slice(0, 135)}
                      {t.prompt.length > 135 ? "…" : ""}
                    </p>
                    <small>
                      {t.split} · v{t.version} · {t.criteria.length} criteria
                    </small>
                  </article>
                ))}
              </div>
            </>
          );
        }}
      </Load>
    </section>
  );
}
function ReferenceAnswers({ task }: { task: Task }) {
  const [open, setOpen] = useState(false),
    [index, setIndex] = useState(0);
  const files = [task.reference, ...task.alternatives];
  return (
    <div className="panel">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        Reference and alternative answers
      </button>
      {open && (
        <>
          <label>
            Artifact
            <select
              aria-label="Artifact"
              value={index}
              onChange={(e) => setIndex(Number(e.target.value))}
            >
              {files.map((_, i) => (
                <option key={i} value={i}>
                  {i ? "Alternative " + i : "Reference answer"}
                </option>
              ))}
            </select>
          </label>
          <p>{task.reference_explanation}</p>
          <Suspense fallback={<pre>{files[index]}</pre>}>
            <CodeEditor
              value={files[index]}
              language={
                /^[\[{]/.test(files[index].trim()) ? "json" : "plaintext"
              }
            />
          </Suspense>
        </>
      )}
    </div>
  );
}
