import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import dashboard from "../../app/generated/dashboard.json" with { type: "json" };

const routes = [
  { path: "/", heading: "From evidence to governed action.", nav: "Overview" },
  { path: "/radar", heading: "Evidence Radar", nav: "Radar" },
  { path: "/twin", heading: "Population Twin", nav: "Population Twin" },
  { path: "/architect", heading: "Strategy Architect", nav: "Architect" },
  { path: "/simulation", heading: "Simulation Lab", nav: "Simulation" },
  { path: "/personas", heading: "Persona Forge", nav: "Persona Forge" },
  { path: "/governance", heading: "Governance Centre", nav: "Governance" },
];

for (const route of routes) {
  test.describe(route.path, () => {
    test("renders, marks the current page and has no serious accessibility violations", async ({ page }) => {
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      const response = await page.goto(route.path);
      expect(response?.status()).toBe(200);
      await expect(page.getByRole("heading", { level: 1, name: route.heading })).toBeVisible();
      await expect(page.getByRole("link", { name: route.nav, exact: true })).toHaveAttribute("aria-current", "page");
      await expect(page.locator("main#main-content")).toHaveCount(1);

      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
      const serious = results.violations.filter((item) => ["serious", "critical"].includes(item.impact ?? ""));
      expect(serious.map((item) => `${item.id}: ${item.nodes.map((node) => node.target).join(", ")}`)).toEqual([]);
      expect(errors).toEqual([]);
    });
  });
}

test("navigation uses real links and the back button works", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Governance", exact: true }).click();
  await expect(page).toHaveURL(/\/governance$/);
  await page.getByRole("link", { name: "Radar", exact: true }).click();
  await expect(page).toHaveURL(/\/radar$/);
  await page.goBack();
  await expect(page).toHaveURL(/\/governance$/);
});

test("skip link moves focus to the main content", async ({ page, isMobile }) => {
  test.skip(isMobile, "keyboard flow");
  await page.goto("/twin");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to content" });
  await expect(skip).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#main-content$/);
});

test("overview shows engine figures, not hand-typed ones", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".decision-score")).toHaveText(String(dashboard.governance.saturation.score));
  await expect(page.getByText(`${dashboard.simulation.meanAdoption}%`).first()).toBeVisible();
});

test("radar: Ctrl+K focuses the filter and filtering works", async ({ page, isMobile }) => {
  test.skip(isMobile, "keyboard shortcut");
  await page.goto("/radar");
  await page.waitForLoadState("networkidle"); // shortcut listener attaches after hydration
  await page.keyboard.press("Control+k");
  const search = page.getByRole("searchbox", { name: "Filter indexed evidence" });
  await expect(search).toBeFocused();
  await search.fill("business");
  await expect(page.getByRole("status").filter({ hasText: "chunks" })).toHaveText(
    `1 of ${dashboard.radar.records.length} chunks`,
  );
  await search.fill("zzzz-no-match");
  await expect(page.getByText("No evidence matches")).toBeVisible();
});

test("simulation: preview is labelled as interpolated from engine runs", async ({ page }) => {
  await page.goto("/simulation");
  await page.waitForLoadState("networkidle");
  await expect(page.locator(".method-label")).toContainText("Committed demo run");
  await page.getByRole("slider", { name: "Dosage" }).fill("0.8");
  await page.getByRole("button", { name: /Run scenario preview/ }).click();
  await expect(page.locator(".method-label")).toContainText("Interpolated from 1,331 engine runs");
  await expect(page.getByRole("heading", { level: 2, name: "Blocked by risk review" })).toBeVisible();
});

test("governance: audit trail is reachable and the hash chain is verified", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Open audit trail" }).click();
  await expect(page).toHaveURL(/\/governance#audit-trail$/);
  await expect(page.getByText(/Hash chain verified/)).toBeVisible();
});

test("API: health and preview", async ({ request }) => {
  const health = await request.get("/api/health");
  expect((await health.json()).version).toBe(dashboard.version);
  const bad = await request.post("/api/scenario/preview", { data: { reach: 2, clarity: 0.5, dosage: 0.5 } });
  expect(bad.status()).toBe(422);
  const ok = await request.post("/api/scenario/preview", { data: { reach: 0.6, clarity: 0.8, dosage: 0.5 } });
  const body = await ok.json();
  expect(body.method).toBe("interpolated_engine_grid");
  expect(body.real_deployment_authorised).toBe(false);
});

test("unknown routes return the 404 page", async ({ page }) => {
  const response = await page.goto("/does-not-exist");
  expect(response?.status()).toBe(404);
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});

test("architect lists every message variant from the engine", async ({ page }) => {
  await page.goto("/architect");
  const list = page.locator(".message-list li");
  await expect(list).toHaveCount(dashboard.architect.messages.length);
  for (const message of dashboard.architect.messages) {
    await expect(page.getByText(message.name, { exact: true })).toBeVisible();
  }
});

test("simulation shows the exposure share of each message", async ({ page }) => {
  await page.goto("/simulation");
  for (const message of dashboard.simulation.messageMix) {
    await expect(page.locator(".message-mix").getByText(message.name)).toBeVisible();
  }
});
