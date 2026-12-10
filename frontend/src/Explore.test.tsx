import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import Explore from "./Explore";
import { api, getRuns, getReport } from "./data";
import { failureObservations } from "./ExploreAnalysis";
import type { Row } from "./exploreShared";
vi.mock("./data", () => ({
  api: vi.fn(),
  apiBlob: vi.fn(),
  getReport: vi.fn(),
  getRuns: vi.fn(),
  assetBase: "/fixtures/",
}));

beforeEach(() => {
  vi.resetAllMocks();
});
function mount(page: string, demo = false, path = "/" + page) {
  const select = vi.fn();
  render(
    <MemoryRouter initialEntries={[path]}>
      <Explore page={page} demo={demo} runId="test-run" onRun={select} />
    </MemoryRouter>,
  );
  return select;
}
it("creates fixture configurations explicitly and waits for a separate execution", async () => {
  vi.mocked(getRuns).mockResolvedValue([]);
  vi.mocked(api).mockResolvedValue({ id: "new-run" });
  const select = mount("experiments");
  fireEvent.click(screen.getByText("Create offline experiment"));
  fireEvent.change(screen.getByLabelText("Name"), {
    target: { value: "Case study" },
  });
  fireEvent.click(screen.getByText("Create fixture run"));
  await screen.findByText(/Created new-run/);
  expect(api).toHaveBeenCalledTimes(1);
  expect(api).toHaveBeenCalledWith("/experiments", {
    name: "Case study",
    split: "development",
  });
  expect(select).toHaveBeenCalledWith("new-run");
});
it("records JSON input against the selected lab through the authenticated endpoint", async () => {
  vi.mocked(api).mockImplementation(async (path) => {
    if (path === "/labs")
      return [{ id: "page-window", domain: "coding", prompt: "Count rows" }];
    if (path === "/labs/experimental" || path === "/labs/controls") return [];
    if (path.endsWith("/submissions"))
      return {
        id: "submission-01",
        created: "2026-12-10",
        response: "0",
        result: {
          passed: false,
          checks: [{ id: "size", passed: false, detail: "wrong count" }],
        },
      };
    throw Error(path);
  });
  mount("labs", false, "/labs?lab=page-window");
  fireEvent.change(await screen.findByLabelText("Response as JSON"), {
    target: { value: "0" },
  });
  fireEvent.click(screen.getByText("Grade and save"));
  await screen.findByText(/submission-01/);
  expect(api).toHaveBeenCalledWith("/labs/page-window/submissions", {
    response: "0",
  });
});
it("never fetches a raw credentialed report to browse a public snapshot", async () => {
  vi.mocked(getReport).mockResolvedValue({
    id: "test-run",
    config: { name: "Example", split: "development" },
    provenance: { mode: "fixture" },
    tasks: [],
    rows: [],
    metrics: {},
    created: "2026-12-01",
    basis: "recorded",
  });
  mount("reports", true);
  await screen.findByText("Example");
  await waitFor(() =>
    expect(screen.getByText(/0 response records/)).toBeVisible(),
  );
  expect(api).not.toHaveBeenCalled();
  expect(
    screen.getByLabelText("Assessment basis").querySelectorAll("option"),
  ).toHaveLength(1);
});
it("distinguishes pending review from an invalid generation format", () => {
  const row = {
    evaluation: {
      status: "pending_review",
      criteria: [
        { criterion_id: "c1", status: "pending", expected: "Explain" },
        { criterion_id: "c2", status: "fail", expected: "Return JSON" },
      ],
    },
    generation: { status: "ok" },
    checks: [{ criterion_id: "c2", observed: "invalid JSON at character 2" }],
  } as unknown as Row;
  expect(failureObservations(row).map((f) => f.kind)).toEqual([
    "Pending human review",
    "Invalid output",
  ]);
});
