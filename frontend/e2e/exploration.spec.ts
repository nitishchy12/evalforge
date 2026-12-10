import { randomUUID } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";

async function connect(page: Page) {
  await page.goto("/#/settings");
  await page
    .getByLabel("API token", { exact: true })
    .fill(process.env.EVALFORGE_E2E_TOKEN!);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await expect(
    page.getByText("Local API connected", { exact: true }),
  ).toBeVisible();
}

test("local fixture execution, evidence exports and immutable regression decision", async ({
  page,
  request,
}) => {
  const name = "Acceptance " + randomUUID().slice(0, 8);
  const headers = {
    Authorization: `Bearer ${process.env.EVALFORGE_E2E_TOKEN}`,
  };
  await connect(page);
  await page.getByRole("link", { name: "Experiments", exact: true }).click();
  await page.getByText("Create offline experiment", { exact: true }).click();
  await page.getByLabel("Name", { exact: true }).fill(name);
  const created = page.waitForResponse(
    (r) => r.url().endsWith("/api/experiments") && r.status() === 201,
  );
  await page.getByRole("button", { name: "Create fixture run" }).click();
  const { id } = await (await created).json();
  const card = page
    .getByRole("article")
    .filter({ has: page.getByRole("heading", { name, exact: true }) });
  const done = page.waitForResponse(
    (r) => r.url().endsWith("/" + id + "/execute") && r.ok(),
  );
  await card.getByRole("button", { name: "Execute fixture" }).click();
  await done;
  await card.getByRole("link", { name: "Open report" }).click();
  const adjudicated = page.waitForResponse(
    (r) => r.url().includes("/" + id + "/report?basis=adjudicated") && r.ok(),
  );
  await page.getByLabel("Assessment basis").selectOption("adjudicated");
  expect((await (await adjudicated).json()).basis).toBe("adjudicated");
  const response = page.waitForResponse(
    (r) =>
      r.url().endsWith("/" + id + "/export/csv?basis=adjudicated") && r.ok(),
  );
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "CSV", exact: true }).click();
  const artifact = await download;
  const stream = await artifact.createReadStream();
  expect(artifact.suggestedFilename()).toBe("evalforge-" + id + ".csv");
  const chunks: Buffer[] = [];
  for await (const chunk of stream!) chunks.push(Buffer.from(chunk));
  expect((await response).headers()["content-type"]).toContain("text/csv");
  const canonical = await request.get(
    "/api/experiments/" + id + "/export/csv?basis=adjudicated",
    { headers },
  );
  expect(canonical.ok()).toBe(true);
  expect(Buffer.concat(chunks)).toEqual(await canonical.body());

  await page
    .getByRole("link", { name: "Regression analysis", exact: true })
    .click();
  await page.getByLabel("Disposition").selectOption("defer");
  const rationale =
    "Wait for independent ratings on pending semantic criteria.";
  await page.getByLabel("Rationale", { exact: true }).fill(rationale);
  await page.getByRole("button", { name: "Save decision" }).click();
  await expect(page.getByText("Decision recorded.")).toBeVisible();
  const result = await request.get("/api/experiments/" + id + "/report", {
    headers,
  });
  expect(result.ok()).toBeTruthy();
  expect((await result.json()).annotations).toEqual(
    expect.arrayContaining([
      expect.objectContaining({
        kind: "decision",
        data: expect.objectContaining({
          decision: "defer",
          reason: rationale,
          baseline: id,
          candidate: id,
        }),
      }),
    ]),
  );
});

test("local archive, grounded answer, rationale and verifiable control inputs", async ({
  page,
  request,
}) => {
  await connect(page);
  await page.getByRole("link", { name: "Datasets", exact: true }).click();
  await page.getByLabel("Search tasks").fill("math-draw");
  await page.getByRole("link", { name: "math-draw", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Task specification" }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Reference and alternative answers" })
    .click();
  await page.getByLabel("Artifact", { exact: true }).selectOption("1");
  await expect(page.getByLabel("Artifact", { exact: true })).toHaveValue("1");
  await page.getByRole("link", { name: "Benchmark labs", exact: true }).click();
  await page
    .getByRole("link", { name: "harbor-capacity", exact: true })
    .click();
  await page
    .getByText("works-8 · Harbor works office", { exact: false })
    .click();
  await expect(page.getByText(/temporarily loses 8/)).toBeVisible();
  const rationale = "The March 8 order applies during the March 10 tide.";
  await page.getByLabel("Response as JSON").fill(
    JSON.stringify({
      capacity: 28,
      citations: {
        route: "desk-4",
        license: "permit-7",
        restriction: "works-8",
      },
    }),
  );
  await page.getByLabel("Review rationale (optional)").fill(rationale);
  const persisted = page.waitForResponse(
    (r) =>
      r.url().endsWith("/harbor-capacity/submissions") && r.status() === 201,
  );
  await page.getByRole("button", { name: "Grade and save" }).click();
  const { id } = await (await persisted).json();
  const read = await request.get("/api/labs/submissions/" + id, {
    headers: { Authorization: `Bearer ${process.env.EVALFORGE_E2E_TOKEN}` },
  });
  expect(await read.json()).toMatchObject({
    rationale,
    result: { passed: true },
  });
  await page.getByText("baseline · expected outcome", { exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Control input", exact: true }),
  ).toBeVisible();
});
