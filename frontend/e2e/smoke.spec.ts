import { expect, test } from "@playwright/test";

test("overview loads, domain card opens drawer, suppression is visible", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Klassenansicht – keine Einzelbewertung von Schüler:innen")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Klassenübersicht" })).toBeVisible();
  await page.getByRole("button", { name: /Details zu Mit KI interagieren/ }).click();
  const drawer = page.getByRole("dialog");
  await expect(drawer).toBeVisible();
  await expect(drawer.getByText("Kompetenzen", { exact: true })).toBeVisible();
  await expect(drawer.getByText("Keine Einzelbewertung", { exact: false })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(drawer).toBeHidden();
  // sparse week -> everything hidden
  await page.getByLabel("Klasse").selectOption("9C-2027");
  await page.getByLabel("Woche").selectOption("2026-W47");
  await expect(page.getByLabel(/Weniger als 5 Einträge/).first()).toBeVisible();
});

test("language toggle and every page renders", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Switch language to English" }).click();
  await expect(page.getByText("Class view – no individual grading of pupils")).toBeVisible();
  for (const [path, heading] of [["/tips", "Next lesson"], ["/uncertainty", "Uncertainty"], ["/validation", "Teacher validation"],
    ["/transparency", "Transparency"], ["/upload", "Upload data"]] as const) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: heading, level: 1 })).toBeVisible();
  }
});

test("teacher validation updates kappa", async ({ page }) => {
  await page.goto("/validation");
  await page.getByRole("button", { name: /Warteschlange mit 10/ }).click();
  for (let i = 1; i <= 5; i++) {
    await expect(page.getByText(`${i} von 10`)).toBeVisible();
    await page.keyboard.press("1");
  }
  await expect(page.getByText("6 von 10")).toBeVisible();
  await expect(page.getByText("Einträge bewertet").locator("xpath=following-sibling::dd[1]")).toHaveText("5");
});

test("upload rejects the two PII rows", async ({ page }) => {
  await page.goto("/upload");
  await page.setInputFiles('input[type="file"]', "../docs/demo/demo_upload.csv");
  await expect(page.getByText("wegen personenbezogener Daten verworfen")).toBeVisible();
  await expect(page.locator(".num", { hasText: /^2$/ }).first()).toBeVisible();
});
