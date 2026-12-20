import { test } from "@playwright/test";

// Not a test of behaviour: captures docs/figures/ui_*.png for the report, slides and demo fallback.
test.skip(!process.env.SCREENSHOTS, "set SCREENSHOTS=1 to capture UI screenshots");

const out = (n: string) => `../docs/figures/ui_${n}.png`;

test("capture", async ({ page }) => {
  await page.goto("/app/");
  await page.getByRole("heading", { name: "Klasse 8A-2027" }).waitFor();
  await page.waitForTimeout(400);
  await page.screenshot({ path: out("1_overview_de"), fullPage: true });
  await page.getByRole("button", { name: /Details zu Mit KI interagieren/ }).click();
  await page.waitForTimeout(400);
  await page.screenshot({ path: out("1b_drawer_de") });
  await page.keyboard.press("Escape");
  await page.getByLabel("Klasse").selectOption("9C-2027");
  await page.getByLabel("Woche").selectOption("2026-W47");
  await page.waitForTimeout(500);
  await page.screenshot({ path: out("1c_suppressed_de"), fullPage: true });
  await page.getByLabel("Klasse").selectOption("8A-2027");
  await page.waitForTimeout(500);
  await page.getByRole("heading", { name: "Nächste Stunde" }).scrollIntoViewIfNeeded();
  await page.screenshot({ path: out("2_tips_de") });
  await page.goto("/app/decides");
  await page.waitForTimeout(800);
  for (const d of await page.locator("details.more").all()) await d.evaluate((x) => ((x as HTMLDetailsElement).open = true));
  await page.waitForTimeout(1200);
  await page.screenshot({ path: out("3_uncertainty_de"), fullPage: true });
  await page.goto("/app/decides");
  await page.getByRole("button", { name: "10 Protokolle zuordnen" }).click();
  await page.waitForTimeout(400);
  for (const [i, k] of ["1", "2", "1"].entries()) {
    await page.getByText(`${i + 1} von 10`).waitFor();
    await page.keyboard.press(k);
  }
  await page.waitForTimeout(500);
  await page.screenshot({ path: out("4_validation_de"), fullPage: true });
  await page.screenshot({ path: out("5_transparency_de"), fullPage: true });
  await page.goto("/app/upload");
  await page.getByRole("button", { name: "Demo-Datei testen" }).click();
  await page.getByText("wegen personenbezogener Daten verworfen").waitFor();
  await page.screenshot({ path: out("6_upload_de"), fullPage: true });
  await page.getByRole("button", { name: "Switch language to English" }).click();
  await page.goto("/app/");
  await page.waitForTimeout(700);
  await page.screenshot({ path: out("7_overview_en"), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(400);
  await page.screenshot({ path: out("8_mobile_en"), fullPage: false });
});
