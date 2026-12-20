import type { Page } from "@playwright/test";

/**
 * The app opens in English. Specs that click German labels start the tab in German once, like a teacher who chose
 * "Deutsch" before; the language toggle still works afterwards because the seed is applied only on the first load.
 */
export async function startInGerman(page: Page) {
  await page.addInitScript(() => {
    if (!sessionStorage.getItem("langSeeded")) {
      localStorage.setItem("lang", "de");
      sessionStorage.setItem("langSeeded", "1");
    }
  });
}
