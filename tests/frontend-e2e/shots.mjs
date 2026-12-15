/**
 * Die Karten knipsen: die Kinderkarte, die Elternkarte und das Panel.
 *
 * Der Browser meldet sich mit dem Elternkonto an und laedt die Seiten des
 * Dashboards. Die Bilder sind die des README (``docs/bilder/``).
 */

import { chromium } from "playwright";
import { BASE } from "./ha.mjs";

const EXE =
  process.env.CHROMIUM ||
  "/root/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome";
const ACCOUNT = { user: "eltern", password: "test1234" };

const browser = await chromium.launch({
  executablePath: EXE,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

const context = await browser.newContext({
  viewport: { width: 1100, height: 1000 },
  locale: "de-DE",
  deviceScaleFactor: 2,
});
const page = await context.newPage();
page.on("pageerror", (error) => console.log("SEITENFEHLER:", String(error).slice(0, 200)));

await page.goto(`${BASE}/lovelace`, { waitUntil: "domcontentloaded" });
await page.waitForSelector("#username", { timeout: 30000, state: "visible" });
await page.fill("#username", ACCOUNT.user);
await page.fill("#password", ACCOUNT.password);
await page.press("#password", "Enter");
await page.waitForTimeout(6000);

for (const [path, file, whole] of [
  ["/lovelace/kind", "karte-kind.png", false],
  ["/lovelace/eltern", "karte-eltern.png", false],
  ["/lerntausch", "panel.png", true],
]) {
  await page.goto(`${BASE}${path}`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(9000);
  if (whole) {
    await page.screenshot({ path: file });
  } else {
    await page.locator("ha-card").first().screenshot({ path: file });
  }
  console.log(`${file} geschrieben (${path}).`);
}

await browser.close();
console.log("FERTIG");
