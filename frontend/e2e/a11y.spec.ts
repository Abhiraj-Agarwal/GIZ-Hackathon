import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { startInGerman } from "./lang";

/**
 * Automated WCAG 2.2 AA scan (axe-core) of every screen a teacher can reach.
 * Axe finds roughly a third of real accessibility problems; keyboard and
 * screen-reader passes are still manual. A failing scan lists rule, impact
 * and the offending selectors so the fix is obvious from the test output.
 */
const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function scan(page: Page, label: string) {
  await page.waitForLoadState("networkidle"); // scan the loaded page, not a loading frame
  const { violations } = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  const report = violations.map((v) => `[${v.impact}] ${v.id}: ${v.help}\n    ${v.nodes.slice(0, 5).map((n) => n.target.join(" ")).join("\n    ")}`);
  expect(report, `${label}\n${report.join("\n")}`).toEqual([]);
}

/** Open every closed "More" disclosure so the scan also covers secondary detail (charts, tables, label). */
async function openAll(page: Page) {
  const closed = page.locator("details:not([open]) > summary");
  for (let guard = 0; guard < 20 && (await closed.count()) > 0; guard++) await closed.first().click();
  await page.waitForLoadState("networkidle");
}

async function english(page: Page) {
  await page.getByRole("button", { name: "Switch language to English" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
}

for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  test.describe(`${viewport.width}px`, () => {
    // Reduced motion: index.css then skips the page fade, so contrast is measured on the settled page, not mid-fade.
    test.use({ viewport, reducedMotion: "reduce" });

    test("product site (EN and DE) and privacy page", async ({ page }) => {
      await page.goto("/");
      await scan(page, "product site / (EN)");
      await page.locator("header").getByRole("button", { name: "Deutsch" }).click();
      await expect(page.locator("html")).toHaveAttribute("lang", "de");
      await scan(page, "product site / (DE)");
      await page.goto("/privacy.html");
      await scan(page, "privacy page");
    });

    test("class page, DE and EN, with the domain drawer open", async ({ page }) => {
      await startInGerman(page);
      await page.goto("/app/");
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await scan(page, "class page (DE)");
      await page.getByRole("button", { name: /Details zu Mit KI interagieren/ }).click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await scan(page, "class page, domain drawer open");
      await page.keyboard.press("Escape");
      await english(page);
      await scan(page, "class page (EN)");
      await openAll(page);
      await scan(page, "class page (EN), all detail open");
    });

    test("class page with a sparse week (k-anonymity hatching)", async ({ page }) => {
      await startInGerman(page);
      await page.goto("/app/");
      await page.getByLabel("Klasse").selectOption("9C-2027");
      await page.getByLabel("Woche").selectOption("2026-W47");
      await expect(page.getByLabel(/Weniger als 5 Einträge/).first()).toBeVisible();
      await scan(page, "class page, sparse week");
    });

    test("how it decides", async ({ page }) => {
      await startInGerman(page);
      await page.goto("/app/decides");
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await scan(page, "decides page (DE)");
    });

    test("check, with every disclosure and the validation session open", async ({ page }) => {
      await startInGerman(page);
      await page.goto("/app/check");
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await scan(page, "check page (DE)");
      await openAll(page);
      await scan(page, "check page, all detail open");
      await page.getByRole("button", { name: "10 Protokolle zuordnen" }).click();
      await expect(page.getByText("1 von 10")).toBeVisible();
      await scan(page, "check page, validation open");
    });

    test("upload, empty and after the demo file", async ({ page }) => {
      await startInGerman(page);
      await page.goto("/app/upload");
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await scan(page, "upload page, empty");
      await page.getByRole("button", { name: "Demo-Datei testen" }).click();
      await expect(page.getByText("wegen personenbezogener Daten verworfen")).toBeVisible();
      await scan(page, "upload page, result");
    });
  });
}

test.describe("keyboard", () => {
  test.use({ reducedMotion: "reduce" });
  test.beforeEach(async ({ page }) => { await startInGerman(page); });

  test("domain drawer keeps focus inside and returns it to the row", async ({ page }) => {
    await page.goto("/app/");
    const row = page.getByRole("button", { name: /Details zu Mit KI interagieren/ });
    await row.focus();
    await page.keyboard.press("Enter");
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    for (let i = 0; i < 12; i++) {
      await page.keyboard.press("Tab");
      expect(await dialog.evaluate((d) => d.contains(document.activeElement))).toBe(true);
    }
    await page.keyboard.press("Shift+Tab");
    expect(await dialog.evaluate((d) => d.contains(document.activeElement))).toBe(true);
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(row).toBeFocused();
  });

  test("decision switch moves with the arrow keys and shows each case", async ({ page }) => {
    await page.goto("/app/decides");
    const sorted = page.getByRole("radio", { name: "Zugeordnet" });
    await expect(sorted).toBeChecked();
    await expect(page.getByText(/^Zugeordnet: /)).toBeVisible();
    await sorted.focus();
    await page.keyboard.press("ArrowRight");
    await expect(page.getByRole("radio", { name: "Zwei Bereiche" })).toBeChecked();
    await expect(page.getByText(/^Weil: /)).toBeVisible();
  });
});
