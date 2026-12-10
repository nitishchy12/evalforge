import { useEffect, useState } from "react";
import type { ReactNode } from "react";

export type Side = "A" | "B";
export type Basis = "recorded" | "adjudicated" | "judge";
export type Run = {
  id: string;
  created: string;
  status: string;
  config: {
    name: string;
    split: string;
    a: { model: string; provider: string };
    b: { model: string; provider: string };
  };
  provenance: { dataset_version?: string; mode?: string };
};
export type Criterion = {
  id: string;
  description: string;
  kind: string;
  weight: number;
  critical: boolean;
};
export type Task = {
  id: string;
  version: string;
  split: string;
  category: string;
  family: string;
  difficulty: string;
  prompt: string;
  requests: string[];
  constraints: string[];
  expectations: string[];
  reference: string;
  reference_explanation: string;
  alternatives: string[];
  adversaries: { response: string; reason: string; target: string }[];
  criteria: Criterion[];
  common_mistakes: string[];
  sources: string[];
};
export type Check = {
  criterion_id: string;
  expected: string;
  status: string;
  observed: string;
  evidence: string;
  metadata?: { error_class?: string };
};
export type Row = {
  task_id: string;
  category: string;
  side: Side;
  generation: {
    status: string;
    model: string;
    error?: string | null;
    text: string | null;
  };
  checks: Check[];
  evaluation: {
    status: string;
    success: boolean | null;
    criteria: {
      criterion_id: string;
      status: string;
      expected: string;
      critical: boolean;
      severity?: string | null;
      evidence: string;
    }[];
  };
};
export type Case = {
  task_id: string;
  control: string;
  criterion_id: string | null;
  expected: string;
  observed: string;
  status: string;
  response: string;
  results: Check[];
};
export type Comparison = {
  improved: string[];
  regressed: string[];
  unchanged: string[];
  excluded: string[];
  denominator: number;
  delta: number | null;
  families?: number;
  bootstrap_95?: number[] | null;
};
export type Snapshot = Run & {
  basis: Basis;
  tasks: Task[];
  rows: Row[];
  metrics: { paired?: Comparison; sides?: unknown };
  controls: {
    cases: Case[];
    false_positives: number;
    false_negatives: number;
    errors: number;
    manual_cases: number;
  };
  annotations: { kind?: string; data?: unknown }[];
};

type State<T> = { key: string; value?: T; error?: string };
export function useLoad<T>(
  key: string,
  loader: (signal: AbortSignal) => Promise<T>,
) {
  const [state, set] = useState<State<T>>({ key: "" });
  useEffect(() => {
    const ac = new AbortController();
    loader(ac.signal)
      .then((value) => {
        if (!ac.signal.aborted) set({ key, value });
      })
      .catch((reason) => {
        if (!ac.signal.aborted) set({ key, error: message(reason) });
      });
    return () => ac.abort();
  }, [key, loader]);
  return state.key === key ? state : { key };
}
export function message(e: unknown) {
  return e instanceof Error ? e.message : String(e);
}
export function Load<T>({
  state,
  children,
}: {
  state: State<T>;
  children: (value: T) => ReactNode;
}) {
  if (state.error)
    return (
      <p role="alert" className="panel">
        {state.error}
      </p>
    );
  if (state.value === undefined)
    return (
      <p role="status" className="panel">
        Loading evidence…
      </p>
    );
  return <>{children(state.value)}</>;
}
export function Json({ value }: { value: unknown }) {
  return <pre className="evidence-code">{JSON.stringify(value, null, 2)}</pre>;
}
export function Pill({ children }: { children: ReactNode }) {
  return <span className="explore-pill">{children}</span>;
}
export function Head({ title, sub }: { title: string; sub: string }) {
  return (
    <header className="explore-head">
      <h1>{title}</h1>
      <p>{sub}</p>
    </header>
  );
}
export function Filter({
  label,
  value,
  items,
  onChange,
}: {
  label: string;
  value: string;
  items: string[];
  onChange: (v: string) => void;
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">All</option>
        {items.map((n) => (
          <option key={n}>{n}</option>
        ))}
      </select>
    </label>
  );
}
export function unique(values: string[]) {
  return [...new Set(values)].sort();
}
export function download(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob),
    a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
