import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";

const api = "http://127.0.0.1:8129";
const auth = { Authorization: `Bearer ${process.env.EVALFORGE_E2E_TOKEN}` };

async function open(page: Page, route: string) {
  await page.goto(`/#/${route}`);
  await expect(page.getByRole("main").first()).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
}

async function capture(page: Page, label: string) {
  if (process.env.EVALFORGE_CAPTURE !== "1") return;
  const folder = resolve("../reports/screenshots/v1.1");
  await mkdir(folder, { recursive: true });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: resolve(folder, label + ".png"), animations: "disabled" });
}

async function navigate(page: Page, name: string) {
  // Client navigation preserves the in-memory owner session.
  await page.evaluate((path) => { location.hash = "/" + path; }, name);
}

async function connect(page: Page) {
  await open(page, "settings");
  await page.getByLabel("API token", { exact: true }).fill(process.env.EVALFORGE_E2E_TOKEN!);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await expect(page.getByRole("button", { name: "Disconnect" })).toBeVisible();
}

test("demo routes render usable pages without API access", async ({ page }) => {
  const errors: string[] = [];
  const backend: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  await page.route("**/api/**", (route) => {
    backend.push(route.request().url());
    return route.abort();
  });
  const headings = new Set<string>();
  for (const name of [
    "overview", "experiments", "datasets", "arena", "review", "rubrics", "labs",
    "controls", "reports", "failures", "regression", "academy", "settings",
  ]) {
    await open(page, name);
    const heading = await page.getByRole("heading", { level: 1 }).first().innerText();
    headings.add(heading);
    const width = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(width, name + " overflows the desktop viewport").toBeLessThanOrEqual(1441);
  }
  expect(headings.size).toBe(13);
  expect(errors).toEqual([]);
  expect(backend).toEqual([]);
});

test("protected requests reject missing credentials and observations persist", async ({ request }) => {
  expect((await request.get(api + "/experiments")).status()).toBe(401);
  const created = await request.post(api + "/experiments", {
    headers: auth, data: { name: "Browser verification", task_ids: ["math-draw"] },
  });
  expect(created.status()).toBe(201);
  const { id } = await created.json();
  expect((await request.post(api + `/experiments/${id}/execute`, { headers: auth })).ok()).toBeTruthy();
  const report = await request.get(api + `/experiments/${id}/report`, { headers: auth });
  expect((await report.json()).rows).toHaveLength(2);
  const exported = await request.get(api + `/experiments/${id}/export/csv`, { headers: auth });
  expect(exported.headers()["content-disposition"]).toContain(".csv");
});

test("real local workspace connects through the browser and forgets credentials on reload", async ({ page }) => {
  await connect(page);
  const stored = await page.evaluate(() => JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)]));
  expect(stored).not.toContain(process.env.EVALFORGE_E2E_TOKEN!);
  await page.reload();
  await open(page, "settings");
  await expect(page.getByLabel("API token", { exact: true })).toHaveValue("");
});

test("mobile overview fits the viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page, "overview");
  await expect(page.locator("main svg.recharts-surface").first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
  await capture(page, "mobile-overview");
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("navigation", { name: "Workspace navigation" })
    .getByRole("link", { name: /settings/i }).click();
  await expect(page.getByRole("heading", { name: "Settings", exact: true })).toBeVisible();
});

test("laptop and tablet layouts keep the overview and explorer within the viewport", async ({ page }) => {
  for (const [width, height] of [[1280, 800], [820, 1180]]) {
    await page.setViewportSize({ width, height });
    for (const route of ["overview", "datasets", "experiments", "rubrics"]) {
      await open(page, route);
      expect(await page.evaluate(() => document.documentElement.scrollWidth), route + " at " + width)
        .toBeLessThanOrEqual(width + 1);
    }
  }
});

test("keyboard skip navigation and chart data provide direct access to outcomes", async ({ page }) => {
  await open(page, "overview");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await page.getByRole("button", { name: "Show data table" }).click();
  const table = page.getByRole("table", { name: "Successful / determined outcomes" });
  await expect(table.getByRole("columnheader", { name: "Candidate B" })).toBeVisible();
  await expect(table.getByRole("row", { name: /Math/ })).toBeVisible();
});

test("benchmark explorer filters tasks and opens the full contract", async ({ page }) => {
  await open(page, "datasets");
  const search = page.getByRole("searchbox", { name: "Search tasks" });
  await search.fill("math-draw");
  await expect(page.getByText("1 matching tasks", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "math-draw", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Task specification" })).toBeVisible();
  await page.getByText("Reference and alternative answers", { exact: true }).click();
  await expect(page.getByRole("heading", { name: "Grading criteria" })).toBeVisible();
});

test("local blind review stores a human abstention and restores queue progress", async ({ page, request }) => {
  const create = await request.post(api + "/experiments", {
    headers: auth, data: { name: "Reviewer acceptance fixture", task_ids: ["math-draw"] },
  });
  expect(create.status()).toBe(201);
  const { id } = await create.json();
  expect((await request.post(api + `/experiments/${id}/execute`, { headers: auth })).status()).toBe(200);
  await connect(page);
  await navigate(page, "review");
  await page.getByLabel("Select experiment").selectOption(id);
  await page.getByLabel("Reviewer identifier").fill("browser-reviewer");
  await page.getByRole("button", { name: "Load review queue" }).click();
  await page.getByRole("button", { name: "math-draw", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Response A" })).toBeVisible();
  await capture(page, "human-review");
  await page.keyboard.press("Alt+4");
  await page.getByLabel("Preference rationale").fill("Insufficient evidence for this test review.");
  await page.getByLabel("Suggested improvement").fill("Collect a second independent assessment.");
  await page.getByRole("button", { name: "Submit assessment" }).click();
  await expect(page.getByText("Assessment saved.")).toBeVisible();
  const q = await request.post(api + `/review-queue/${id}`, { headers: auth, data: { reviewer: "browser-reviewer" } });
  expect(await q.json()).toMatchObject({ completed: 1, total: 1 });
});

test("lab assessment and rubric version survive browser navigation", async ({ page, request }) => {
  await connect(page);
  await navigate(page, "labs?lab=dispatch-chart");
  await page.getByLabel("Leading depot").fill("Nacre");
  await page.getByLabel("Margin in crates").fill("4");
  const stored = page.waitForResponse((r) => r.url().includes("/labs/dispatch-chart/submissions") && r.status() === 201);
  await page.getByRole("button", { name: "Grade and save" }).click();
  const { id } = await (await stored).json();
  const read = await request.get(api + "/labs/submissions/" + id, { headers: auth });
  expect((await read.json()).result.passed).toBe(true);
  await navigate(page, "rubrics");
  await page.getByLabel("Rubric name").fill("browser-evidence");
  await page.getByRole("button", { name: "Validate and preview" }).click();
  await expect(page.getByText("Rubric validated.")).toBeVisible();
  await page.getByRole("button", { name: "Save version" }).click();
  await expect(page.getByText("Immutable version saved.")).toBeVisible();
  const saved = await request.get(api + "/rubrics/browser-evidence/1", { headers: auth });
  expect((await saved.json()).name).toBe("browser-evidence");
});

test("published report export downloads a real CSV", async ({ page }) => {
  await open(page, "reports");
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "CSV", exact: true }).click();
  const file = await downloaded;
  const stream = await file.createReadStream();
  if (!stream) throw new Error("Download body unavailable");
  let contents = "";
  for await (const chunk of stream) contents += chunk.toString();
  expect(file.suggestedFilename()).toMatch(/\.csv$/);
  const header = contents.split(/\r?\n/, 1)[0].split(",");
  expect(header).toEqual(expect.arrayContaining(["experiment", "assessment_basis", "task", "side", "model", "response"]));
  expect(contents).toContain("math-draw");
});

test("gallery renders loaded evidence on the documentation routes", async ({ page }) => {
  const screens = [
    ["overview", "dark-overview"],
    ["arena", "model-arena"],
    ["experiments", "experiment-directory"],
    ["reports", "experiment-details"],
    ["datasets", "benchmark-explorer"],
    ["rubrics", "rubric-studio"],
    ["failures", "failure-analysis"],
    ["regression", "regression-analysis"],
  ];
  for (const [route, label] of screens) {
    await open(page, route);
    await expect(page.getByText(/loading (?:recorded )?evidence/i)).toHaveCount(0);
    await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
    if (route === "reports") {
      await expect(page.getByRole("button", { name: "CSV", exact: true })).toBeVisible();
      await page.getByText("Metrics and provenance", { exact: true }).click();
    }
    if (route === "overview") await expect(page.locator("main svg.recharts-surface").first()).toBeVisible();
    if (route === "arena") await expect(page.getByRole("heading", { name: "Response A" })).toBeVisible();
    if (route === "failures") await page.getByRole("main").locator("details summary").first().click();
    if (route === "regression") {
      await expect(page.getByText(/paired outcomes/)).toBeVisible();
      await page.getByRole("main").locator("details summary").first().click();
    }
    await capture(page, label);
  }
});

test("connection errors remain actionable and empty searches are recoverable", async ({ page }) => {
  await open(page, "settings");
  await page.getByLabel("API token", { exact: true }).fill("intentionally-invalid-test-value");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("Authentication failed");
  await navigate(page, "experiments");
  const search = page.getByRole("searchbox", { name: "Search experiments" });
  await search.fill("synthetic-absent-run");
  await expect(page.getByText("No experiments match these filters.")).toBeVisible();
  await search.fill("");
  await expect(page.getByRole("link", { name: "Open report" }).first()).toBeVisible();
});

test("a static fixture failure can be retried through the shell", async ({ page }) => {
  await page.route("**/fixtures/runs.json", (route) => route.fulfill({ status: 503, body: "" }));
  await open(page, "overview");
  const error = page.getByRole("alert").filter({ hasText: "Run list unavailable" });
  await expect(error).toBeVisible();
  await page.unroute("**/fixtures/runs.json");
  await error.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByLabel("Select experiment")).toBeVisible();
});

test("theme preference survives reload and command search opens a page", async ({ page }) => {
  await open(page, "overview");
  await page.getByRole("button", { name: "Switch to light theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.locator("main svg.recharts-surface").first()).toBeVisible();
  await capture(page, "light-overview");
  await page.keyboard.press("Control+k");
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await dialog.getByLabel("Search pages").fill("settings");
  await dialog.getByLabel("Search pages").press("Enter");
  await expect(page.getByRole("heading", { name: "Workspace connection" })).toBeVisible();
});
