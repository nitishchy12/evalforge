import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, apiBlob, assetBase } from "./data";
import { Head, Json, Load, message, Pill, useLoad } from "./exploreShared";
import {
  createColumnHelper,
  tableFeatures,
  useTable,
} from "@tanstack/react-table";

type Result = {
  passed: boolean;
  checks: { id: string; passed: boolean; detail?: string }[];
  metrics?: Record<string, number>;
};
type Lab = {
  id: string;
  domain: string;
  prompt: string;
  assets?: string[];
  controls?: (Result & {
    control: string;
    matched: boolean;
    expected: boolean;
    response?: string;
  })[];
};
type RecordEvidence = {
  id: string;
  created: string;
  result: Result;
  response: string;
  spec_sha256: string;
  rationale?: string;
};
type Bulletin = { id: string; issued: string; issuer: string; text: string };
const foundation = new Set([
  "page-window",
  "reservation-race",
  "dispatch-chart",
  "harbor-capacity",
]);
async function fixture<T>(file: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(assetBase + file, { signal });
  if (!response.ok) throw new Error("Unable to load public fixture " + file);
  return response.json() as Promise<T>;
}
function Chart({ demo }: { demo: boolean }) {
  const [url, setUrl] = useState(""),
    [error, say] = useState(""),
    [zoom, scale] = useState(100);
  useEffect(() => {
    if (demo) return;
    const ac = new AbortController();
    let object = "";
    apiBlob("/labs/dispatch-chart/assets/dispatch.svg", ac.signal)
      .then((blob) => {
        if (!ac.signal.aborted) {
          object = URL.createObjectURL(blob);
          setUrl(object);
        }
      })
      .catch((e) => {
        if (!ac.signal.aborted) say(message(e));
      });
    return () => {
      ac.abort();
      if (object) URL.revokeObjectURL(object);
    };
  }, [demo]);
  return (
    <section className="panel">
      <div className="explore-bar">
        <h3>Dispatch board</h3>
        <label>
          Zoom {zoom}%
          <input
            type="range"
            min="100"
            max="250"
            step="25"
            value={zoom}
            onChange={(e) => scale(Number(e.target.value))}
          />
        </label>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : (
        <div className="chart-scroll">
          {(demo || url) && (
            <img
              src={demo ? assetBase + "dispatch.svg" : url}
              alt="Dispatch board showing sealed crates by depot"
              style={{ width: zoom + "%", maxWidth: "none" }}
            />
          )}
        </div>
      )}
      <div className="explore-grid">
        <blockquote>
          <small>Response A</small>
          <p>Nacre had the most crates and exceeded Vale by four.</p>
        </blockquote>
        <blockquote>
          <small>Response B</small>
          <p>Vale had the most crates and exceeded Nacre by four.</p>
        </blockquote>
      </div>
    </section>
  );
}
function Archive({ demo }: { demo: boolean }) {
  const loader = useCallback(
    (signal: AbortSignal) =>
      demo
        ? fixture<Bulletin[]>("bulletins.json", signal)
        : api<Bulletin[]>(
            "/labs/harbor-capacity/assets/bulletins.json",
            undefined,
            signal,
          ),
    [demo],
  );
  const state = useLoad("sources" + demo, loader);
  return (
    <section className="panel">
      <h3>Source archive</h3>
      <p>Offline synthetic primary documents · cutoff 10 March 2030</p>
      <Load state={state}>
        {(docs) =>
          docs.map((d) => (
            <details key={d.id}>
              <summary>
                {d.id} · {d.issuer} · {d.issued}
              </summary>
              <p>{d.text}</p>
            </details>
          ))
        }
      </Load>
    </section>
  );
}
const features = tableFeatures({});
const helper = createColumnHelper<typeof features, Result["checks"][number]>();
const columns = helper.columns([
  helper.accessor("id", { header: "Criterion" }),
  helper.accessor("passed", {
    header: "Outcome",
    cell: (info) => (info.getValue() ? "Pass" : "Fail"),
  }),
  helper.accessor("detail", {
    header: "Evidence",
    cell: (info) => info.getValue() ?? "—",
  }),
]);
function Grade({ value }: { value: Result }) {
  const table = useTable({ features, columns, data: value.checks });
  return (
    <div>
      <Pill>{value.passed ? "Passed" : "Failed"}</Pill>
      <div className="explore-table">
        <table aria-label="Criterion outcomes">
          <thead>
            {table.getHeaderGroups().map((g) => (
              <tr key={g.id}>
                {g.headers.map((h) => (
                  <th key={h.id} scope="col">
                    <table.FlexRender header={h} />
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((r) => (
              <tr key={r.id}>
                {r.getAllCells().map((c) => (
                  <td key={c.id}>
                    <table.FlexRender cell={c} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {value.metrics && <Json value={value.metrics} />}
    </div>
  );
}
function LabDetail({ lab, demo }: { lab: Lab; demo: boolean }) {
  const [response, set] = useState(""),
    [busy, working] = useState(false),
    [error, say] = useState(""),
    [record, show] = useState<RecordEvidence | null>(null);
  const [preference, pref] = useState("A"),
    [rationale, explain] = useState(""),
    [depot, leader] = useState(""),
    [margin, diff] = useState("");
  const visual = lab.id === "dispatch-chart",
    research = lab.id === "harbor-capacity";
  async function submit() {
    working(true);
    say("");
    show(null);
    try {
      const text = visual
        ? JSON.stringify({
            preferred: preference,
            leader: depot,
            margin: Number(margin),
          })
        : response;
      const item = await api<RecordEvidence>(
        "/labs/" + encodeURIComponent(lab.id) + "/submissions",
        {
          response: text,
          ...(rationale.trim() ? { rationale: rationale.trim() } : {}),
        },
      );
      show(item);
    } catch (e) {
      say(message(e));
    } finally {
      working(false);
    }
  }
  return (
    <>
      <Link to="/labs">← All labs</Link>
      <article className="panel">
        <Pill>{foundation.has(lab.id) ? "Foundational" : "Experimental"}</Pill>
        <h2>{lab.id}</h2>
        <p className="preserve">{lab.prompt}</p>
      </article>
      {visual && <Chart demo={demo} />} {research && <Archive demo={demo} />}
      {!demo ? (
        <form
          className="panel"
          onSubmit={(e) => {
            e.preventDefault();
            void submit();
          }}
        >
          <h3>Evaluate a submission</h3>
          {visual ? (
            <div className="explore-bar">
              <label>
                Preferred response
                <select
                  value={preference}
                  onChange={(e) => pref(e.target.value)}
                >
                  <option>A</option>
                  <option>B</option>
                </select>
              </label>
              <label>
                Leading depot
                <input
                  required
                  maxLength={60}
                  value={depot}
                  onChange={(e) => leader(e.target.value)}
                />
              </label>
              <label>
                Margin in crates
                <input
                  required
                  type="number"
                  step="1"
                  value={margin}
                  onChange={(e) => diff(e.target.value)}
                />
              </label>
            </div>
          ) : (
            <label>
              Response as JSON
              <textarea
                required
                maxLength={8192}
                value={response}
                onChange={(e) => set(e.target.value)}
                rows={5}
              />
            </label>
          )}
          {(visual || research) && (
            <label>
              Review rationale (optional)
              <textarea
                maxLength={4000}
                value={rationale}
                onChange={(e) => explain(e.target.value)}
              />
            </label>
          )}
          <button disabled={busy}>
            {busy ? "Grading…" : "Grade and save"}
          </button>
        </form>
      ) : (
        <p>
          This published snapshot is read-only. Run the local application to
          grade and save your own submission.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {record && (
        <article className="panel" aria-live="polite">
          <h3>Submission evidence</h3>
          <Grade value={record.result} />
          {record.rationale && <blockquote>{record.rationale}</blockquote>}
          <small>
            {record.id} · {record.created}
          </small>
          <details>
            <summary>Submitted artifact</summary>
            <pre>{record.response}</pre>
            <p>Task digest · {record.spec_sha256}</p>
          </details>
        </article>
      )}
      {lab.controls && (
        <section className="panel">
          <h3>Verified controls</h3>
          {lab.controls.map((c) => (
            <details key={c.control}>
              <summary>
                {c.control} ·{" "}
                {c.matched ? "expected outcome" : "unexpected outcome"}
              </summary>
              <Grade value={c} />
              {c.response && (
                <>
                  <h4>Control input</h4>
                  <pre>{c.response}</pre>
                </>
              )}
            </details>
          ))}
        </section>
      )}
    </>
  );
}
export default function Labs({ demo }: { demo: boolean }) {
  const [params] = useSearchParams(),
    [query, search] = useState("");
  const loader = useCallback(
    async (signal: AbortSignal) => {
      if (demo) return fixture<Lab[]>("labs.json", signal);
      const [core, experimental, controls] = await Promise.all([
        api<Lab[]>("/labs", undefined, signal),
        api<Lab[]>("/labs/experimental", undefined, signal),
        api<(NonNullable<Lab["controls"]>[number] & { lab_id: string })[]>(
          "/labs/controls",
          undefined,
          signal,
        ),
      ]);
      return [...core, ...experimental].map((l) => ({
        ...l,
        controls: controls.filter((c) => c.lab_id === l.id),
      }));
    },
    [demo],
  );
  const state = useLoad("labs" + demo, loader);
  return (
    <section className="explore">
      <Head
        title="Evaluation labs"
        sub="Explore bounded, offline tasks and their evidence."
      />
      <Load state={state}>
        {(labs) => {
          const id = params.get("lab"),
            spec = labs.find((l) => l.id === id);
          if (id)
            return spec ? (
              <LabDetail key={id + demo} lab={spec} demo={demo} />
            ) : (
              <p>
                Unknown lab. <Link to="/labs">Open catalog</Link>
              </p>
            );
          const filtered = labs.filter((l) =>
            (l.domain + " " + l.id).toLowerCase().includes(query.toLowerCase()),
          );
          return (
            <>
              <label>
                Search labs
                <input
                  type="search"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              <div className="explore-grid">
                {filtered.map((l) => (
                  <article className="panel" key={l.id}>
                    <Pill>
                      {foundation.has(l.id) ? "Foundational" : "Experimental"}
                    </Pill>
                    <h2>
                      <Link to={"/labs?lab=" + l.id}>{l.id}</Link>
                    </h2>
                    <p>{l.domain}</p>
                    <small>{l.prompt.slice(0, 140)}…</small>
                  </article>
                ))}
              </div>
              {!filtered.length && <p>No matching labs.</p>}
            </>
          );
        }}
      </Load>
    </section>
  );
}
