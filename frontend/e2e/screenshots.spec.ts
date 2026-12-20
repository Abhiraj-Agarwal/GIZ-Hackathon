import { test, type Page } from "@playwright/test";
import { startInGerman } from "./lang";

// Not a test of behaviour: captures docs/figures/ui_*.png for the report, slides, UI guide and demo fallback.
test.skip(!process.env.SCREENSHOTS, "set SCREENSHOTS=1 to capture UI screenshots");
test.use({ reducedMotion: "reduce" });

const out = (n: string) => `../docs/figures/ui_${n}.png`;
const settle = (page: Page) => page.waitForLoadState("networkidle");
const section = (page: Page, id: string) => page.locator(`section[aria-labelledby="${id}"]`);
/** One section of the page, with a 32px margin of paper around it so it does not look cut out. */
async function crop(page: Page, id: string, name: string) {
  const el = section(page, id);
  await el.scrollIntoViewIfNeeded();
  const b = (await el.boundingBox())!;
  const m = 32;
  await page.screenshot({ path: out(name), fullPage: true, clip: { x: b.x - m, y: b.y + (await page.evaluate(() => window.scrollY)) - m, width: b.width + 2 * m, height: b.height + 2 * m } });
}

test("capture", async ({ page }) => {
  // The docs figures are German (ui_*_de); the app itself opens in English.
  await startInGerman(page);
  // 0 — The product site's pictures of the dashboard (English and German, one desktop viewport).
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/app/");
  await page.getByRole("button", { name: "Switch language to English" }).click();
  await page.getByRole("heading", { name: "Class 8A-2027" }).waitFor();
  await settle(page);
  await page.screenshot({ path: "site/dashboard.png" });
  await page.getByRole("button", { name: "Sprache auf Deutsch umstellen" }).click();
  await page.getByRole("heading", { name: "Klasse 8A-2027" }).waitFor();
  await settle(page);
  await page.screenshot({ path: "site/dashboard_de.png" });

  // 1 — Class page: domains, next lesson; the drawer; a sparse week with k=5 hiding.
  await page.goto("/app/");
  await page.getByRole("heading", { name: "Klasse 8A-2027" }).waitFor();
  await settle(page);
  await page.screenshot({ path: out("1_overview_de"), fullPage: true });
  await page.getByRole("button", { name: /Details zu Mit KI interagieren/ }).click();
  await page.getByRole("dialog").waitFor();
  await page.screenshot({ path: out("1b_drawer_de") });
  await page.keyboard.press("Escape");
  await page.getByLabel("Klasse").selectOption("9C-2027");
  await page.getByLabel("Woche").selectOption("2026-W47");
  await settle(page);
  await page.screenshot({ path: out("1c_suppressed_de"), fullPage: true });
  await page.getByLabel("Klasse").selectOption("8A-2027");
  await settle(page);
  await crop(page, "next", "2_tips_de");

  // 3 — How it decides: the pipeline and one decision per case.
  await page.goto("/app/decides");
  await settle(page);
  await page.screenshot({ path: out("3_decides_de"), fullPage: true });
  await crop(page, "pipe", "3b_pipeline_de");
  await crop(page, "ex", "5_decision_sorted_de");
  await page.getByRole("radio", { name: "Zwei Bereiche" }).check({ force: true });
  await crop(page, "ex", "5_decision_left_de");
  await page.getByRole("radio", { name: "Ohne Prüfung angenommen" }).check({ force: true });
  await crop(page, "ex", "5_decision_blind_de");

  // 3c, 5c — Check: test results, the class's reasons, the label; then every disclosure open.
  await page.goto("/app/check");
  await settle(page);
  await page.screenshot({ path: out("3c_check_de"), fullPage: true });
  await crop(page, "lbl", "5c_label_de");
  const closed = page.locator("details:not([open]) > summary");
  while ((await closed.count()) > 0) await closed.first().click();
  await settle(page);
  await page.waitForTimeout(600); // charts measure their width after mounting
  await page.screenshot({ path: out("3d_check_open_de"), fullPage: true });
  await page.goto("/app/check");
  await settle(page);

  // 4 — Teacher check after three labels.
  await page.getByRole("button", { name: "10 Protokolle zuordnen" }).click();
  for (const [i, k] of ["1", "2", "1"].entries()) {
    await page.getByText(`${i + 1} von 10`).waitFor();
    await page.keyboard.press(k);
  }
  await page.getByText("4 von 10").waitFor();
  await settle(page);
  await crop(page, "chk", "4_validation_de");

  // 6 — Upload with the demo file (two rows dropped for personal data).
  await page.goto("/app/upload");
  await page.getByRole("button", { name: "Demo-Datei testen" }).click();
  await page.getByText("wegen personenbezogener Daten verworfen").waitFor();
  await page.screenshot({ path: out("6_upload_de"), fullPage: true });

  // 7, 8 — English, desktop and phone.
  await page.getByRole("button", { name: "Switch language to English" }).click();
  await page.goto("/app/");
  await settle(page);
  await page.screenshot({ path: out("7_overview_en"), fullPage: true });

  // 9 — English crops for the report and the slides (the report is written in English).
  await crop(page, "dom", "en_1_domains");
  await page.getByRole("button", { name: /Details for Engage with AI/ }).click();
  await page.getByRole("dialog").waitFor();
  await page.screenshot({ path: out("en_1b_drawer") });
  await page.keyboard.press("Escape");
  await page.goto("/app/decides");
  await settle(page);
  await crop(page, "pipe", "en_2_pipeline");
  await page.getByRole("radio", { name: "Two domains" }).check({ force: true });
  await crop(page, "ex", "en_2_decision_two");
  await page.getByRole("radio", { name: "Sorted" }).check({ force: true });
  await crop(page, "ex", "en_2_decision_sorted");
  await page.goto("/app/check");
  await settle(page);
  await crop(page, "test", "en_3_tested");
  await crop(page, "cr", "en_3_reasons");
  await crop(page, "lbl", "en_3_label");
  await page.getByRole("button", { name: "Label 10 logs" }).click();
  for (const [i, k] of ["1", "2", "1"].entries()) {
    await page.getByText(`${i + 1} of 10`).waitFor();
    await page.keyboard.press(k);
  }
  await page.getByText("4 of 10").waitFor();
  await settle(page);
  await crop(page, "chk", "en_3_validation");
  await page.goto("/app/upload");
  await page.getByRole("button", { name: /demo file/i }).click();
  await page.getByText("rejected for personal data").first().waitFor();
  await settle(page);
  await page.screenshot({ path: out("en_4_upload"), fullPage: true });
  await page.goto("/app/");
  await settle(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await settle(page);
  await page.screenshot({ path: out("8_mobile_en"), fullPage: false });
  await page.goto("/app/decides");
  await settle(page);
  await page.screenshot({ path: out("8b_mobile_decides_en"), fullPage: false });
});
