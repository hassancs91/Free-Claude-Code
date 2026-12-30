// Shared by the browser checks: opens one local page in Playwright's Chromium with the network shut.
// Usage inside a check: const { page, errors, close } = await openPage(workFolder, "index.html");
import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import path from "node:path";

export async function openPage(work, file) {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await context.route("**/*", (route) =>
    route.request().url().startsWith("file:") ? route.continue() : route.abort(),
  );
  const page = await context.newPage();
  page.setDefaultTimeout(4000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(String(error).slice(0, 200)));
  page.on("dialog", (dialog) => dialog.dismiss().catch(() => {}));
  await page.goto(pathToFileURL(path.join(work, file)).href);
  return { page, errors, close: () => browser.close() };
}

// Runs each named check, never throws, prints "passed/total" and the names that failed.
export async function score(checks) {
  const failed = [];
  for (const [name, check] of checks) {
    let ok = false;
    try {
      ok = Boolean(await check());
    } catch {
      ok = false;
    }
    if (!ok) failed.push(name);
  }
  if (failed.length) console.log("failed: " + failed.join(", "));
  console.log(`${checks.length - failed.length}/${checks.length}`);
}
