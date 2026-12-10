import {
  expect,
  test,
  type APIRequestContext,
  type Page,
} from "@playwright/test";

const backend =
  process.env.EVALFORGE_REVIEW_TEST_API ?? "http://127.0.0.1:8129";
const token = () => process.env.EVALFORGE_E2E_TOKEN!;
const headers = () => ({ Authorization: "Bearer " + token() });

async function create(request: APIRequestContext) {
  const r = await request.post(backend + "/experiments", {
    headers: headers(),
    data: { task_ids: ["math-crate"], name: "Unblinded only" },
  });
  expect(r.status()).toBe(201);
  const { id } = await r.json();
  expect(
    (
      await request.post(backend + `/experiments/${id}/execute`, {
        headers: headers(),
      })
    ).ok(),
  ).toBeTruthy();
  return String(id);
}
async function connect(page: Page) {
  await page.goto("/#/settings");
  await page.getByLabel("API token", { exact: true }).fill(token());
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await expect(page.getByRole("button", { name: "Disconnect" })).toBeVisible();
}
async function open(page: Page, route: string, rid: string) {
  await page.evaluate((target) => {
    location.hash = "/" + target;
  }, route);
  await page.getByLabel("Select experiment").selectOption(rid);
}
async function assignment(page: Page) {
  await page.getByLabel("Reviewer identifier").fill("draft-reviewer");
  await page.getByRole("button", { name: "Load review queue" }).click();
  await page.getByRole("button", { name: "math-crate", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Response A" })).toBeVisible();
}
test("blind draft survives reopening, stays isolated until adjudication, and maps canonical preference", async ({
  page,
  request,
}) => {
  const rid = await create(request);
  await connect(page);
  const calls: string[] = [];
  const collect = (req: { url: () => string }) => {
    const path = new URL(req.url()).pathname;
    if (path.startsWith("/api/")) calls.push(path);
  };
  page.on("request", collect);
  await open(page, "arena", rid);
  await assignment(page);
  await page
    .getByLabel("Preference rationale")
    .fill("This response directly addresses the packing count.");
  await page.keyboard.press("Alt+1");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText(/Draft saved/)).toBeVisible();
  page.off("request", collect);
  await page.reload();
  await connect(page);
  page.on("request", collect);
  await open(page, "review", rid);
  await assignment(page);
  await expect(page.getByText("Saved draft restored.")).toBeVisible();
  await expect(page.getByLabel("Preference rationale")).toHaveValue(
    "This response directly addresses the packing count.",
  );
  await expect(page.getByRole("radio", { name: /Prefer A/ })).toBeChecked();
  await expect(
    page.getByText("Reference evidence", { exact: true }),
  ).toHaveCount(0);
  for (const side of ["A", "B"]) {
    const card = page
      .locator("section")
      .filter({
        has: page.getByRole("heading", {
          name: "Response " + side,
          exact: true,
        }),
      })
      .last();
    const text = await card.locator(".rv-prose").innerText();
    await card.getByLabel("Score for " + side + " · value").selectOption("2");
    await card.getByLabel("Verbatim evidence").fill(text.trim());
    await card
      .getByLabel("Criterion rationale")
      .fill("Checked against the public task requirement.");
  }
  await page
    .getByLabel("Suggested improvement")
    .fill("Include a short independent check.");
  await page.getByRole("button", { name: "Submit assessment" }).click();
  await expect(page.getByText("Assessment saved.")).toBeVisible();
  expect(calls.filter(p=>!p.startsWith("/api/review-queue")&&!p.startsWith("/api/reviews/"))).toEqual([]);
  page.off("request", collect);
  await page
    .getByRole("button", { name: "Open unblinded adjudication" })
    .click();
  await page
    .getByLabel("Assessment to adjudicate")
    .selectOption("draft-reviewer");
  await page
    .getByLabel("Adjudication reason")
    .fill("Review supervisor confirmed the task record.");
  await page.getByRole("button", { name: "Save adjudication" }).click();
  await expect(page.getByText("Adjudication recorded.")).toBeVisible();
  const report = await (
    await request.get(backend + `/experiments/${rid}/report`, {
      headers: headers(),
    })
  ).json();
  expect(report.reviews[0].preference).toEqual(
    report.reviews[0].displayed_first,
  );
  expect(
    report.annotations.some((a: { kind: string }) => a.kind === "resolution"),
  ).toBe(true);
});

test("a saved rubric rates an actual response and retains its first version after reloading", async ({
  page,
  request,
}) => {
  const rid = await create(request);
  const name = "acceptance-" + rid.slice(0, 8);
  await connect(page);
  await open(page, "rubrics", rid);
  await page.getByLabel("Rubric name").fill(name);
  await page.getByRole("button", { name: "Save version" }).click();
  await expect(page.getByLabel("Version", { exact: true })).toHaveValue("2");
  await page.getByLabel("Reviewer identifier").fill("pointwise-reviewer");
  const apply = page
    .locator("section")
    .filter({ has: page.getByRole("heading", { name: "Apply saved rubric" }) })
    .last();
  await apply.getByLabel("Score", { exact: true }).fill("1");
  await apply
    .getByLabel("Evidence quote")
    .fill((await apply.locator(".rv-prose").innerText()).trim());
  await page.getByRole("button", { name: "Record rating" }).click();
  await expect(page.getByText("Rating recorded · 1")).toBeVisible();
  await page.reload();
  await connect(page);
  await open(page, "rubrics", rid);
  await page.getByRole("button", { name: name + " · v1" }).click();
  await expect(page.getByLabel("Version", { exact: true })).toHaveValue("2");
  const report = await (
    await request.get(backend + `/experiments/${rid}/report`, {
      headers: headers(),
    })
  ).json();
  expect(
    report.annotations.find((a: { kind: string }) => a.kind === "rubric_rating")
      .data,
  ).toMatchObject({
    reviewer: "pointwise-reviewer",
    rubric: name,
    score: 1,
    version: 1,
  });
});
