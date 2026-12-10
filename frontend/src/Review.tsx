import { lazy, Suspense, useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { api, getReport } from "./data";
import "./review.css";

type Side = "A" | "B";
type Preference = Side | "tie" | "insufficient";
type Props = { page: string; runId: string; demo: boolean };
type Queue = {
  tasks: { id: string; submitted: boolean }[];
  completed: number;
  total: number;
};
type Criterion = {
  id: string;
  description: string;
  anchors: Record<string, string>;
};
type Blind = {
  token: string;
  prompt: string;
  task_id: string;
  criteria: Criterion[];
  submitted: boolean;
  A: string;
  B: string;
  draft?: {
    preference: Preference | null;
    fields: Record<string, string>;
  } | null;
};
type Rating = {
  criterion_id: string;
  score: number;
  quote: string;
  rationale: string;
};
type Task = {
  id: string;
  prompt: string;
  reference: string;
  criteria: Criterion[];
};
type Observed = {
  task_id: string;
  side: Side;
  generation: { text: string; model: string; status: string };
  evaluation: {
    criteria: { criterion_id: string; status: string; evidence: string }[];
  };
};
type Evidence = {
  tasks: Task[];
  rows: Observed[];
  pairs: {
    task_id: string;
    preference: string;
    rationale: string;
    improvement: string;
  }[];
  reviews: {
    task_id: string;
    reviewer: string;
    preference: string;
    rationale: string;
    uncertain: boolean;
  }[];
  annotations: { kind: string; task_id: string; data: unknown }[];
  agreement: { note: string };
};
type ViewState<T> = { data: T | null; error: string };
const sides: Side[] = ["A", "B"];
const options: Preference[] = ["A", "B", "tie", "insufficient"];
const preferenceNames = {
  A: "Prefer A",
  B: "Prefer B",
  tie: "Tie",
  insufficient: "Insufficient evidence",
};
const issue = (e: unknown) =>
  e instanceof Error ? e.message : "The operation failed.";
const segment = encodeURIComponent;

function useEvidence(rid: string, demo: boolean, revision = 0) {
  const [state, set] = useState<ViewState<Evidence>>({ data: null, error: "" });
  useEffect(() => {
    const ac = new AbortController();
    set({ data: null, error: "" });
    const promise = demo
      ? getReport(rid, true)
      : api<Evidence>(
          `/experiments/${segment(rid)}/report`,
          undefined,
          ac.signal,
        );
    promise
      .then((data) => {
        if (!ac.signal.aborted)
          set({ data: data as unknown as Evidence, error: "" });
      })
      .catch((e) => {
        if (!ac.signal.aborted) set({ data: null, error: issue(e) });
      });
    return () => ac.abort();
  }, [rid, demo, revision]);
  return state;
}

function Feedback({ error, status }: { error?: string; status?: string }) {
  return (
    <>
      {error && (
        <p className="rv-error" role="alert">
          {error}
        </p>
      )}
      {status && <p role="status">{status}</p>}
    </>
  );
}
const MarkdownEvidence = lazy(() => import("./ReviewMarkdown"));
function EvidenceText({ text }: { text: string }) {
  const [msg, setMsg] = useState("");
  return (
    <>
      <div className="rv-prose">
        <Suspense fallback={<span>{text}</span>}>
          <MarkdownEvidence text={text} />
        </Suspense>
      </div>
      <button
        type="button"
        className="rv-link"
        onClick={() => {
          if (!navigator.clipboard) {
            setMsg("Clipboard unavailable.");
            return;
          }
          navigator.clipboard
            .writeText(text)
            .then(() => setMsg("Copied"))
            .catch(() => setMsg("Clipboard unavailable."));
        }}
      >
        Copy response
      </button>
      <span role="status"> {msg}</span>
    </>
  );
}
function Reader({
  prompt,
  reference,
  children,
}: {
  prompt: string;
  reference?: string;
  children?: ReactNode;
}) {
  return (
    <section className="rv-card">
      <h3>Task prompt</h3>
      <p className="rv-prose">{prompt}</p>
      {reference && (
        <details>
          <summary>Reference evidence</summary>
          <p className="rv-prose">{reference}</p>
        </details>
      )}
      {children}
    </section>
  );
}
function BlindAssessment({
  form,
  finish,
}: {
  form: Blind;
  finish: () => void;
}) {
  const [pref, setPref] = useState<Preference | null>(
      form.draft?.preference ?? null,
    ),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(
    form.draft ? "Saved draft restored." : "",
  );
  const saved = form.draft?.fields ?? {};
  const formElement = useRef<HTMLFormElement>(null);
  const [sync, setSync] = useState(true);
  const panels = useRef<Array<HTMLDivElement | null>>([]);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.altKey && !e.ctrlKey && !e.metaKey && /^[1-4]$/.test(e.key)) {
        e.preventDefault();
        setPref(options[Number(e.key) - 1]);
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!pref) {
      setError("Choose a preference, tie, or insufficient evidence.");
      return;
    }
    const fd = new FormData(event.currentTarget);
    const assessments: Record<Side, Rating[]> = { A: [], B: [] };
    for (const side of sides)
      for (const c of form.criteria) {
        const prefix = side + "-" + c.id;
        const value = String(fd.get(prefix + "-score") ?? "");
        const quote = String(fd.get(prefix + "-quote") ?? ""),
          rationale = String(fd.get(prefix + "-note") ?? "").trim();
        if (pref === "insufficient" && value === "" && !quote && !rationale)
          continue;
        if (
          value === "" ||
          !quote.trim() ||
          !form[side].includes(quote) ||
          !rationale
        ) {
          setError(
            `Response ${side}, ${c.id} needs a score, exact response quote, and rationale.`,
          );
          return;
        }
        assessments[side].push({
          criterion_id: c.id,
          score: Number(value),
          quote,
          rationale,
        });
      }
    setBusy(true);
    setError("");
    try {
      await api("/reviews/" + segment(form.token), {
        assessments,
        preference: pref,
        uncertain: pref === "insufficient",
        rationale: fd.get("rationale"),
        improvement: fd.get("improvement"),
      });
      finish();
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  async function saveDraft() {
    if (!formElement.current) return;
    const fields = new FormData(formElement.current);
    fields.delete("preference");
    setBusy(true);
    setNotice("");
    setError("");
    try {
      await api("/review-queue/draft/" + segment(form.token), {
        preference: pref,
        fields: Object.fromEntries(fields),
      });
      setNotice("Draft saved. You can reopen this assignment later.");
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} ref={formElement}>
      <Reader prompt={form.prompt} />
      <label className="rv-toggle">
        <input
          type="checkbox"
          checked={sync}
          onChange={(e) => setSync(e.target.checked)}
        />
        Synchronize response scrolling
      </label>
      <div className="rv-grid">
        {sides.map((side, i) => (
          <section key={side} className="rv-card">
            <h3>Response {side}</h3>
            <div
              className="rv-scroll"
              ref={(el) => {
                panels.current[i] = el;
              }}
              onScroll={(e) => {
                const other = panels.current[1 - i];
                if (
                  sync &&
                  other &&
                  other.scrollTop !== e.currentTarget.scrollTop
                )
                  other.scrollTop = e.currentTarget.scrollTop;
              }}
            >
              <EvidenceText text={form[side]} />
            </div>
            {form.criteria.map((c) => (
              <fieldset key={c.id}>
                <legend>{c.id}</legend>
                <p>{c.description}</p>
                <label>
                  Score for {side} · {c.id}
                  <select
                    name={side + "-" + c.id + "-score"}
                    defaultValue={saved[side + "-" + c.id + "-score"] ?? ""}
                  >
                    <option value="">Unrated</option>
                    {Object.entries(c.anchors).map(([k, v]) => (
                      <option key={k} value={k}>
                        {k} · {v}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Verbatim evidence
                  <textarea
                    name={side + "-" + c.id + "-quote"}
                    defaultValue={saved[side + "-" + c.id + "-quote"]}
                    maxLength={4000}
                  />
                </label>
                <label>
                  Criterion rationale
                  <input
                    name={side + "-" + c.id + "-note"}
                    defaultValue={saved[side + "-" + c.id + "-note"]}
                    maxLength={4000}
                  />
                </label>
              </fieldset>
            ))}
          </section>
        ))}
      </div>
      <section className="rv-card">
        <fieldset>
          <legend>Which response better meets the task?</legend>
          <div className="rv-actions">
            {options.map((p, i) => (
              <label className="rv-choice" key={p}>
                <input
                  type="radio"
                  name="preference"
                  checked={pref === p}
                  onChange={() => setPref(p)}
                />
                {preferenceNames[p]} <kbd>Alt {i + 1}</kbd>
              </label>
            ))}
          </div>
        </fieldset>
        <label>
          Preference rationale
          <textarea
            name="rationale"
            defaultValue={saved.rationale}
            required
            maxLength={4000}
          />
        </label>
        <label>
          Suggested improvement
          <textarea
            name="improvement"
            defaultValue={saved.improvement}
            required
            maxLength={4000}
          />
        </label>
        <Feedback error={error} status={notice} />
        <div className="rv-actions">
          <button
            type="button"
            disabled={busy}
            onClick={() => void saveDraft()}
          >
            Save draft
          </button>
          <button disabled={busy}>Submit assessment</button>
        </div>
      </section>
    </form>
  );
}

function BlindQueue({ rid }: { rid: string }) {
  const [reviewer, setReviewer] = useState(""),
    [identity, setIdentity] = useState("");
  const [queue, setQueue] = useState<Queue | null>(null),
    [form, setForm] = useState<Blind | null>(null);
  const [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false);
  async function load(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setForm(null);
    setQueue(null);
    setNotice("");
    try {
      const who = reviewer.trim();
      const q = await api<Queue>("/review-queue/" + segment(rid), {
        reviewer: who,
      });
      setIdentity(who);
      setQueue(q);
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  async function open(tid: string) {
    setBusy(true);
    setError("");
    setNotice("");
    setForm(null);
    try {
      const f = await api<Blind>(
        `/review-queue/${segment(rid)}/tasks/${segment(tid)}/blind`,
        { reviewer: identity },
      );
      if (f.submitted) {
        setNotice("Already submitted. Reload the queue for current progress.");
      } else {
        setForm(f);
      }
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <form onSubmit={load} className="rv-card rv-inline">
        <label>
          Reviewer identifier
          <input
            value={reviewer}
            onChange={(e) => {
              setReviewer(e.target.value);
              setForm(null);
              setQueue(null);
              setNotice("");
            }}
            maxLength={100}
            required
            disabled={busy}
          />
        </label>
        <button disabled={busy || !reviewer.trim()}>Load review queue</button>
      </form>
      <Feedback error={error} status={notice} />
      {queue && (
        <section className="rv-card">
          <h3>Review queue</h3>
          <p>
            {queue.completed} of {queue.total} assessments submitted by{" "}
            {identity}
          </p>
          <div className="rv-actions">
            {queue.tasks.map((t) => (
              <button
                type="button"
                disabled={busy || t.submitted}
                aria-pressed={form?.task_id === t.id}
                key={t.id}
                onClick={() => void open(t.id)}
              >
                {t.id}
                {t.submitted ? " · submitted" : ""}
              </button>
            ))}
          </div>
        </section>
      )}
      {form && (
        <BlindAssessment
          key={form.token}
          form={form}
          finish={() => {
            setForm(null);
            setNotice("Assessment saved.");
            setQueue((q) =>
              q
                ? {
                    ...q,
                    completed: q.completed + 1,
                    tasks: q.tasks.map((t) =>
                      t.id === form.task_id ? { ...t, submitted: true } : t,
                    ),
                  }
                : q,
            );
          }}
        />
      )}
    </>
  );
}

function Recorded({
  rid,
  demo,
  admin,
}: {
  rid: string;
  demo: boolean;
  admin: boolean;
}) {
  const [refresh, setRefresh] = useState(0),
    [selected, setSelected] = useState(""),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false);
  const state = useEvidence(rid, demo, refresh),
    data = state.data;
  if (!data)
    return (
      <Feedback
        error={state.error}
        status={state.error ? "" : "Loading recorded evidence…"}
      />
    );
  const task = data.tasks.find((t) => t.id === selected) ?? data.tasks[0];
  if (!task) return <p>No recorded tasks.</p>;
  const rows = data.rows.filter((r) => r.task_id === task.id),
    pair = data.pairs.find((p) => p.task_id === task.id);
  const reviews = data.reviews.filter((r) => r.task_id === task.id);
  async function record(kind: "judge" | "resolve", body: unknown) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api(
        `/experiments/${segment(rid)}/tasks/${segment(task.id)}/${kind}`,
        body,
      );
      setNotice(
        kind === "judge"
          ? "Fixture judge result recorded."
          : "Adjudication recorded.",
      );
      setRefresh((x) => x + 1);
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p className="rv-note">
        {demo
          ? "Read-only snapshot · Recorded fixture assessments"
          : "Adjudication workspace · Canonical response identities are visible"}
      </p>
      <label>
        Recorded task
        <select
          value={task.id}
          onChange={(e) => {
            setSelected(e.target.value);
            setNotice("");
            setError("");
          }}
        >
          {data.tasks.map((t) => (
            <option key={t.id}>{t.id}</option>
          ))}
        </select>
      </label>
      <Reader prompt={task.prompt} reference={task.reference} />
      <div className="rv-grid">
        {rows.map((r) => (
          <article key={r.side} className="rv-card">
            <h3>Response {r.side}</h3>
            <p>{r.generation.model}</p>
            <EvidenceText text={r.generation.text} />
            <details>
              <summary>Criterion evidence</summary>
              {r.evaluation.criteria.map((c) => (
                <p key={c.criterion_id}>
                  <strong>
                    {c.criterion_id} · {c.status}
                  </strong>
                  <br />
                  {c.evidence}
                </p>
              ))}
            </details>
          </article>
        ))}
      </div>
      {pair && (
        <div className="rv-card">
          <h3>Recorded preference · {pair.preference}</h3>
          <p>{pair.rationale}</p>
          <p>{pair.improvement}</p>
        </div>
      )}
      {admin && (
        <section className="rv-card">
          <h3>Review history</h3>
          <p>{data.agreement.note}</p>
          {reviews.length === 0 ? (
            <p>No submitted human assessments for this task.</p>
          ) : (
            reviews.map((r) => (
              <p key={r.reviewer}>
                <strong>
                  {r.reviewer} · {r.preference}
                </strong>
                <br />
                {r.rationale}
              </p>
            ))
          )}
          {data.annotations
            .filter(
              (a) =>
                a.task_id === task.id &&
                ["resolution", "llm_judge"].includes(a.kind),
            )
            .map((a, i) => (
              <details key={i}>
                <summary>
                  {a.kind === "resolution"
                    ? "Adjudication"
                    : "Judge assessment"}
                </summary>
                <pre>{JSON.stringify(a.data, null, 2)}</pre>
              </details>
            ))}
          {!demo && (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const fields = new FormData(e.currentTarget);
                  void record("resolve", {
                    reviewer: fields.get("reviewer"),
                    reason: fields.get("reason"),
                  });
                }}
              >
                <label>
                  Assessment to adjudicate
                  <select name="reviewer" required defaultValue="">
                    <option value="">Select reviewer</option>
                    {reviews
                      .filter((r) => !r.uncertain)
                      .map((r) => (
                        <option key={r.reviewer}>{r.reviewer}</option>
                      ))}
                  </select>
                </label>
                <label>
                  Adjudication reason
                  <textarea required name="reason" maxLength={4000} />
                </label>
                <button disabled={busy || !reviews.some((r) => !r.uncertain)}>
                  Save adjudication
                </button>
              </form>
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  void record("judge", { provider: "fixture", model: "judge" })
                }
              >
                Run offline fixture judge
              </button>
            </>
          )}
        </section>
      )}
      <Feedback error={error} status={notice} />
    </>
  );
}

type Dimension = {
  id: string;
  description: string;
  kind: "binary" | "ordinal" | "numeric";
  maximum: number;
  weight: number;
  anchors: Record<string, string>;
  required: boolean;
  critical: boolean;
  evidence_required: boolean;
};
type Rubric = {
  name: string;
  version: number;
  aggregation: "weighted_mean";
  criteria: Dimension[];
};
type Version = Pick<Rubric, "name" | "version">;
const dimension = (): Dimension => ({
  id: "grounding",
  description: "Identifies the source supporting the claim.",
  kind: "binary",
  maximum: 1,
  weight: 1,
  anchors: {
    "0": "No supporting source identified",
    "1": "Supporting source identified",
  },
  required: true,
  critical: false,
  evidence_required: true,
});
const initialRubric = (): Rubric => ({
  name: "source-grounding",
  version: 1,
  aggregation: "weighted_mean",
  criteria: [dimension()],
});
const levels = (kind: Dimension["kind"], max: number) =>
  kind === "ordinal" ? Array.from({ length: max + 1 }, (_, i) => i) : [0, max];
function draftError(r: Rubric): string {
  const validId = /^[a-z][a-z0-9-]{0,63}$/;
  if (!validId.test(r.name) || !Number.isInteger(r.version) || r.version < 1)
    return "Choose a lowercase rubric identifier and a positive integer version.";
  if (new Set(r.criteria.map((c) => c.id)).size !== r.criteria.length)
    return "Each criterion needs a unique identifier.";
  if (Math.abs(r.criteria.reduce((s, c) => s + c.weight, 0) - 1) > 1e-9)
    return "The criterion weights must add up to 1.";
  for (const c of r.criteria) {
    if (!validId.test(c.id) || !c.description.trim())
      return "Each criterion needs a valid identifier and a behavioral description.";
    if (c.weight <= 0 || c.weight > 1)
      return "Each weight must be greater than zero and at most one.";
    if (c.critical && !c.required)
      return "A critical criterion must be required.";
    if (levels(c.kind, c.maximum).some((n) => !c.anchors[n]?.trim()))
      return "Describe each score anchor for " + c.id + ".";
  }
  return "";
}

function RateResponse({ rubric, rid }: { rubric: Rubric; rid: string }) {
  const state = useEvidence(rid, false);
  const [idx, setIdx] = useState(0),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false);
  const rows =
      state.data?.rows.filter((r) => r.generation.status === "ok") ?? [],
    row = rows[idx];
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!row) return;
    const fields = new FormData(event.currentTarget);
    const ratings = Object.fromEntries(
      rubric.criteria.map((c) => {
        const raw = fields.get("score-" + c.id);
        return [
          c.id,
          {
            score: raw === "" ? null : Number(raw),
            evidence: fields.get("quote-" + c.id) || null,
          },
        ];
      }),
    );
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api<{ score: number | null }>(
        `/experiments/${segment(rid)}/responses/${segment(row.task_id)}/${row.side}/rubrics/${segment(rubric.name)}/${rubric.version}`,
        { reviewer: fields.get("reviewer"), ratings },
      );
      setNotice("Rating recorded · " + (result.score ?? "Not applicable"));
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="rv-card">
      <h3>Apply saved rubric</h3>
      <p>
        {rubric.name} · v{rubric.version}
      </p>
      <Feedback error={state.error || error} status={notice} />
      {!row ? (
        <p>No successful response available.</p>
      ) : (
        <>
          <label>
            Observed response
            <select
              value={idx}
              onChange={(e) => {
                setIdx(Number(e.target.value));
                setNotice("");
                setError("");
              }}
            >
              {rows.map((r, i) => (
                <option key={i} value={i}>
                  {r.task_id} · {r.side}
                </option>
              ))}
            </select>
          </label>
          <EvidenceText text={row.generation.text} />
          <form key={idx} onSubmit={save}>
            <label>
              Reviewer identifier
              <input name="reviewer" required maxLength={100} />
            </label>
            {rubric.criteria.map((c) => (
              <fieldset key={c.id}>
                <legend>{c.id}</legend>
                <p>{c.description}</p>
                <p>
                  {Object.entries(c.anchors)
                    .map(([k, v]) => k + " = " + v)
                    .join(" · ")}
                </p>
                <label>
                  Score
                  <input
                    type="number"
                    name={"score-" + c.id}
                    required={c.required}
                    min={0}
                    max={c.maximum}
                    step={c.kind === "numeric" ? "any" : 1}
                  />
                </label>
                <label>
                  Evidence quote
                  <input
                    name={"quote-" + c.id}
                    required={c.required && c.evidence_required}
                    maxLength={2000}
                  />
                </label>
              </fieldset>
            ))}
            <button disabled={busy}>Record rating</button>
          </form>
        </>
      )}
    </section>
  );
}
function RubricStudio({ rid, demo }: { rid: string; demo: boolean }) {
  const [draft, setDraft] = useState<Rubric>(initialRubric),
    [saved, setSaved] = useState<Rubric | null>(null),
    [versions, setVersions] = useState<Version[]>([]);
  const [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false),
    [preview, setPreview] = useState(false),
    [importText, setImportText] = useState("");
  useEffect(() => {
    if (demo) return;
    const ac = new AbortController();
    api<Version[]>("/rubrics", undefined, ac.signal)
      .then((v) => {
        if (!ac.signal.aborted) setVersions(v);
      })
      .catch((e) => {
        if (!ac.signal.aborted) setError(issue(e));
      });
    return () => ac.abort();
  }, [demo]);
  function change(next: Rubric) {
    setDraft(next);
    setPreview(false);
    setError("");
    setNotice("");
  }
  function update(i: number, values: Partial<Dimension>) {
    change({
      ...draft,
      criteria: draft.criteria.map((c, j) =>
        j === i ? { ...c, ...values } : c,
      ),
    });
  }
  async function submit(save: boolean, candidate: unknown = draft) {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      const valid = await api<Rubric>(
        save ? "/rubrics" : "/rubrics/validate",
        candidate,
      );
      if (save) {
        setSaved(valid);
        setVersions((v) => [
          ...v,
          { name: valid.name, version: valid.version },
        ]);
        setDraft({ ...valid, version: valid.version + 1 });
      } else {
        setDraft(valid);
        setPreview(true);
      }
      setNotice(save ? "Immutable version saved." : "Rubric validated.");
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  async function load(v: Version) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const target = await api<Rubric>(
        `/rubrics/${segment(v.name)}/${v.version}`,
      );
      setSaved(target);
      change({
        ...target,
        version:
          Math.max(
            ...versions.filter((x) => x.name === v.name).map((x) => x.version),
          ) + 1,
      });
    } catch (e) {
      setError(issue(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p className="rv-note">
        {demo
          ? "Sandbox editor · Changes stay on this page. Connect a local workspace to persist a version."
          : "Versioned scoring criteria and response evidence"}
      </p>
      {!demo && (
        <section className="rv-card">
          <h3>Version history</h3>
          {versions.length === 0 ? (
            <p>No saved rubrics.</p>
          ) : (
            <div className="rv-actions">
              {versions.map((v) => (
                <button
                  key={v.name + ":" + v.version}
                  disabled={busy}
                  onClick={() => void load(v)}
                >
                  {v.name} · v{v.version}
                </button>
              ))}
            </div>
          )}
        </section>
      )}
      <section className="rv-card">
        <h3>Rubric editor</h3>
        <div className="rv-grid">
          <label>
            Rubric name
            <input
              value={draft.name}
              maxLength={64}
              onChange={(e) => change({ ...draft, name: e.target.value })}
            />
          </label>
          <label>
            Version
            <input
              type="number"
              min="1"
              value={draft.version}
              onChange={(e) =>
                change({ ...draft, version: Number(e.target.value) })
              }
            />
          </label>
        </div>
        {draft.criteria.map((c, i) => (
          <fieldset key={i}>
            <legend>Criterion {i + 1}</legend>
            <div className="rv-grid">
              <label>
                Identifier
                <input
                  value={c.id}
                  onChange={(e) => update(i, { id: e.target.value })}
                />
              </label>
              <label>
                Weight
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max="1"
                  value={c.weight}
                  onChange={(e) =>
                    update(i, { weight: Number(e.target.value) })
                  }
                />
              </label>
            </div>
            <label>
              Behavior being measured
              <textarea
                value={c.description}
                onChange={(e) => update(i, { description: e.target.value })}
              />
            </label>
            <div className="rv-grid">
              <label>
                Scale
                <select
                  value={c.kind}
                  onChange={(e) => {
                    const kind = e.target.value as Dimension["kind"];
                    const maximum = kind === "binary" ? 1 : 2;
                    update(i, {
                      kind,
                      maximum,
                      anchors: Object.fromEntries(
                        levels(kind, maximum).map((n) => [
                          n,
                          c.anchors[n] ?? "",
                        ]),
                      ),
                    });
                  }}
                >
                  {["binary", "ordinal", "numeric"].map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              <label>
                Maximum score
                <input
                  type="number"
                  min={1}
                  max={100}
                  disabled={c.kind === "binary"}
                  value={c.maximum}
                  onChange={(e) => {
                    const maximum = Math.min(
                      100,
                      Math.max(1, Math.floor(Number(e.target.value))),
                    );
                    update(i, {
                      maximum,
                      anchors: Object.fromEntries(
                        levels(c.kind, maximum).map((n) => [
                          n,
                          c.anchors[n] ?? "",
                        ]),
                      ),
                    });
                  }}
                />
              </label>
            </div>
            {levels(c.kind, c.maximum).map((n) => (
              <label key={n}>
                Anchor at {n}
                <input
                  value={c.anchors[n] ?? ""}
                  onChange={(e) =>
                    update(i, {
                      anchors: { ...c.anchors, [n]: e.target.value },
                    })
                  }
                />
              </label>
            ))}
            <div className="rv-actions">
              {(["required", "critical", "evidence_required"] as const).map(
                (k) => (
                  <label className="rv-toggle" key={k}>
                    <input
                      type="checkbox"
                      checked={c[k]}
                      onChange={(e) => update(i, { [k]: e.target.checked })}
                    />
                    {k.replace("_", " ")}
                  </label>
                ),
              )}
            </div>
            {draft.criteria.length > 1 && (
              <button
                onClick={() =>
                  change({
                    ...draft,
                    criteria: draft.criteria.filter((_, j) => j !== i),
                  })
                }
              >
                Remove criterion {i + 1}
              </button>
            )}
          </fieldset>
        ))}
        <p>
          Total weight ·{" "}
          {draft.criteria.reduce((s, c) => s + c.weight, 0).toFixed(3)} / 1.000
        </p>
        <div className="rv-actions">
          <button
            disabled={draft.criteria.length >= 32}
            onClick={() =>
              change({
                ...draft,
                criteria: [
                  ...draft.criteria,
                  {
                    ...dimension(),
                    id: "criterion-" + (draft.criteria.length + 1),
                  },
                ],
              })
            }
          >
            Add criterion
          </button>
          <button
            disabled={busy}
            onClick={() => {
              const problem = draftError(draft);
              if (problem) {
                setError(problem);
                return;
              }
              if (demo) {
                setPreview(true);
              } else {
                void submit(false);
              }
            }}
          >
            {demo ? "Preview definition" : "Validate and preview"}
          </button>
          {!demo && (
            <button
              disabled={busy}
              onClick={() => {
                const problem = draftError(draft);
                if (problem) {
                  setError(problem);
                  return;
                }
                void submit(true);
              }}
            >
              Save version
            </button>
          )}
        </div>
        {preview && <pre>{JSON.stringify(draft, null, 2)}</pre>}
        {!demo && (
          <details>
            <summary>Import rubric JSON</summary>
            <label>
              Definition
              <textarea
                value={importText}
                maxLength={128000}
                onChange={(e) => setImportText(e.target.value)}
              />
            </label>
            <button
              disabled={busy}
              onClick={() => {
                try {
                  void submit(false, JSON.parse(importText));
                } catch {
                  setError("Enter a valid JSON definition.");
                }
              }}
            >
              Import and validate
            </button>
          </details>
        )}
        <Feedback error={error} status={notice} />
      </section>
      {saved && (
        <>
          <details className="rv-card">
            <summary>
              Saved definition · {saved.name} v{saved.version}
            </summary>
            <pre>{JSON.stringify(saved, null, 2)}</pre>
          </details>
          {rid && (
            <RateResponse
              rubric={saved}
              rid={rid}
              key={[rid, saved.name, saved.version].join("/")}
            />
          )}
        </>
      )}
    </>
  );
}
function Workspace({ page, runId, demo }: Props) {
  const [admin, setAdmin] = useState(false);
  const title =
    page === "rubrics"
      ? "Rubric Studio"
      : page === "arena"
        ? "Model Arena"
        : "Human review";
  return (
    <div className="rv-work">
      <h1>{title}</h1>
      {page === "rubrics" ? (
        <RubricStudio rid={runId} demo={demo} />
      ) : !runId ? (
        <p>Select a completed experiment to begin.</p>
      ) : (
        <>
          {page === "review" && !demo && (
            <div className="rv-actions">
              <button aria-pressed={!admin} onClick={() => setAdmin(false)}>
                Blind assessment
              </button>
              <button aria-pressed={admin} onClick={() => setAdmin(true)}>
                Open unblinded adjudication
              </button>
            </div>
          )}
          {demo || admin ? (
            <Recorded rid={runId} demo={demo} admin={page === "review"} />
          ) : (
            <BlindQueue rid={runId} />
          )}
        </>
      )}
    </div>
  );
}
export default function Review(props: Props) {
  return (
    <Workspace
      key={[props.page, props.runId, String(props.demo)].join("/")}
      {...props}
    />
  );
}
