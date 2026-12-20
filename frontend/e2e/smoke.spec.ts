import { expect, test } from "@playwright/test";
import { startInGerman } from "./lang";

test("opens in English; the top-right button switches to German and the choice is kept", async ({ page }) => {
  await page.goto("/app/");
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("heading", { name: "Class 8A-2027", level: 1 })).toBeVisible();
  await page.getByRole("button", { name: "Sprache auf Deutsch umstellen" }).click();
  await expect(page.getByRole("heading", { name: "Klasse 8A-2027", level: 1 })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Klasse 8A-2027", level: 1 })).toBeVisible();
});

test("class page loads, domain row opens drawer, suppression is visible", async ({ page }) => {
  await startInGerman(page);
  await page.goto("/app/");
  await expect(page.getByRole("heading", { name: "Klasse 8A-2027", level: 1 })).toBeVisible();
  await expect(page.getByText("Nur Klassensummen.", { exact: false })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Nächste Stunde" })).toBeVisible();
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

test("language toggle, every page renders, old pages redirect", async ({ page }) => {
  await startInGerman(page);
  await page.goto("/app/");
  await page.getByRole("button", { name: "Switch language to English" }).click();
  await expect(page.getByRole("heading", { name: "Class 8A-2027", level: 1 })).toBeVisible();
  for (const [path, heading] of [["/app/decides", "How it decides"], ["/app/check", "Check"], ["/app/upload", "Upload logs"]] as const) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: heading, level: 1 })).toBeVisible();
  }
  await page.goto("/app/tips");
  await expect(page).toHaveURL(/\/app\/?$/);
  await page.goto("/app/validation");
  await expect(page).toHaveURL(/\/app\/check$/);
});

test("teacher validation updates kappa", async ({ page }) => {
  await startInGerman(page);
  await page.goto("/app/check");
  await page.getByRole("button", { name: "10 Protokolle zuordnen" }).click();
  for (let i = 1; i <= 5; i++) {
    await expect(page.getByText(`${i} von 10`)).toBeVisible();
    await page.keyboard.press("1");
  }
  await expect(page.getByText("6 von 10")).toBeVisible();
  await expect(page.getByText("nach 5 Protokollen", { exact: false })).toBeVisible();
});

test("upload rejects the two PII rows", async ({ page }) => {
  await startInGerman(page);
  await page.goto("/app/upload");
  await page.setInputFiles('input[type="file"]', "../docs/demo/demo_upload.csv");
  await expect(page.getByText("wegen personenbezogener Daten verworfen")).toBeVisible();
  await expect(page.locator("dd.num", { hasText: /^2$/ }).first()).toBeVisible();
});

test("demo file button uploads the bundled demo file", async ({ page }) => {
  await startInGerman(page);
  await page.goto("/app/upload");
  await page.getByRole("button", { name: "Demo-Datei testen" }).click();
  await expect(page.getByText("wegen personenbezogener Daten verworfen")).toBeVisible();
});

test("product site at / links into the dashboard", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "AI literacy dashboard for teachers", level: 1 })).toBeVisible();
  await page.locator("main").getByRole("link", { name: "Open the dashboard" }).click();
  await expect(page).toHaveURL(/\/app\/?$/);
  await expect(page.getByRole("heading", { name: "Class 8A-2027", level: 1 })).toBeVisible();
  // old dashboard bookmarks are redirected under /app, then to the merged page
  await page.goto("/tips");
  await expect(page).toHaveURL(/\/app\/?$/);
});

test("product site switches to German top right, and the dashboard follows", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await page.locator("header").getByRole("button", { name: "Deutsch" }).click();
  await expect(page.getByRole("heading", { name: "KI-Kompetenz-Dashboard für Lehrkräfte", level: 1 })).toBeVisible();
  await expect(page.getByRole("heading", { name: "AI literacy dashboard for teachers" })).toBeHidden();
  await page.locator("main").getByRole("link", { name: "Dashboard öffnen" }).click();
  await expect(page.getByRole("heading", { name: "Klasse 8A-2027", level: 1 })).toBeVisible();
});
