import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import Review from "./Review";
import ReviewMarkdown from "./ReviewMarkdown";
import { api, getReport } from "./data";
vi.mock("./data", () => ({ api: vi.fn(), getReport: vi.fn() }));

beforeEach(() => {
  vi.resetAllMocks();
});

it("keeps hidden canonical metadata out of a local blind assessment and records a real submission", async () => {
  vi.mocked(api).mockImplementation(async (path) => {
    if (path === "/review-queue/r")
      return { total: 1, completed: 0, tasks: [{ id: "t", submitted: false }] };
    if (path.endsWith("/blind"))
      return {
        token: "safe",
        prompt: "How many?",
        task_id: "t",
        criteria: [],
        submitted: false,
        A: "first text",
        B: "second text",
      };
    if (path === "/reviews/safe") return { status: "recorded" };
    if (path === "/review-queue/draft/safe") return { status: "saved" };
    throw Error("Unexpected " + path);
  });
  render(<Review page="arena" runId="r" demo={false} />);
  fireEvent.change(screen.getByLabelText("Reviewer identifier"), {
    target: { value: "sam" },
  });
  fireEvent.click(screen.getByText("Load review queue"));
  fireEvent.click(await screen.findByRole("button", { name: "t" }));
  await screen.findByText("first text");
  fireEvent.click(screen.getByRole("radio", { name: /insufficient/i }));
  fireEvent.change(screen.getByLabelText("Preference rationale"), {
    target: { value: "Missing context." },
  });
  fireEvent.change(screen.getByLabelText("Suggested improvement"), {
    target: { value: "Provide the supporting records." },
  });
  fireEvent.click(screen.getByText("Save draft"));
  await screen.findByText(/Draft saved/);
  fireEvent.click(screen.getByText("Submit assessment"));
  await screen.findByText("1 of 1 assessments submitted by sam");
  expect(api).toHaveBeenCalledWith(
    "/reviews/safe",
    expect.objectContaining({ preference: "insufficient", uncertain: true }),
  );
  expect(vi.mocked(api).mock.calls.map((call) => call[0])).toEqual([
    "/review-queue/r",
    "/review-queue/r/tasks/t/blind",
    "/review-queue/draft/safe",
    "/reviews/safe",
  ]);
  expect(getReport).not.toHaveBeenCalled();
});

it("renders local math and code while external content stays inert", () => {
  const text =
    "Try $x^2$.\n\n`print(2)`\n\n![outside](https://example.org/image) [source](https://example.org/page) <iframe src='https://example.org'></iframe>";
  const { container } = render(<ReviewMarkdown text={text} />);
  expect(container.querySelector("math")).toBeTruthy();
  expect(container.querySelector("code")).toHaveTextContent("print(2)");
  expect(container.querySelectorAll("img, a, iframe, script")).toHaveLength(0);
});
it("retains a submitted immutable rubric while preparing the next version", async () => {
  const rubric = {
    name: "source-grounding",
    version: 1,
    aggregation: "weighted_mean",
    criteria: [
      {
        id: "grounding",
        description: "Identifies the source supporting the claim.",
        kind: "binary",
        maximum: 1,
        weight: 1,
        anchors: { 0: "Absent", 1: "Present" },
        required: true,
        critical: false,
        evidence_required: true,
      },
    ],
  };
  vi.mocked(api).mockImplementation(async (path) =>
    path === "/rubrics/validate" ? rubric : [],
  );
  render(<Review page="rubrics" runId="" demo={false} />);
  fireEvent.click(screen.getByText("Add criterion"));
  fireEvent.click(screen.getByText("Validate and preview"));
  expect(screen.getByRole("alert")).toHaveTextContent(
    /unique identifier|weights/,
  );
  fireEvent.click(screen.getByText("Remove criterion 2"));
  vi.mocked(api).mockImplementation(async (_path, body) => body ?? []);
  fireEvent.click(screen.getByText("Save version"));
  await screen.findByText("Immutable version saved.");
  expect(screen.getByLabelText("Version")).toHaveValue(2);
  expect(
    within(
      screen.getByRole("heading", { name: "Version history" }).parentElement!,
    ).getByRole("button", { name: /v1/ }),
  ).toBeInTheDocument();
});
it("only requests identifiable adjudication evidence after explicitly opening it", async () => {
  vi.mocked(api).mockResolvedValue({ tasks: [], reviews: [], annotations: [] });
  render(<Review page="review" runId="r" demo={false} />);
  expect(api).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText("Open unblinded adjudication"));
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith(
      "/experiments/r/report",
      undefined,
      expect.anything(),
    ),
  );
});
