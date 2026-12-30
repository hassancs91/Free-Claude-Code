// Check this task: node check.mjs <work folder> <folder for the screenshot>. Prints passed/total.
import fs from "node:fs";
import path from "node:path";
import { openPage, score } from "../shared/browser.mjs";

const [work, shots] = process.argv.slice(2);
if (!fs.existsSync(path.join(work, "index.html"))) {
  console.log("failed: no index.html");
  console.log("0/11");
  process.exit(0);
}
const { page, errors, close } = await openPage(work, "index.html");
const add = async (desc, amount, category) => {
  await page.fill("#desc", desc);
  await page.fill("#amount", amount);
  if (category) await page.selectOption("#category", { label: category });
  await page.click("#add");
};
const rows = () => page.locator("#list li").count();
const total = async () => parseFloat((await page.textContent("#total")).replace(/[^0-9.\-]/g, ""));
const near = (a, b) => Math.abs(a - b) < 0.005;

await score([
  ["adds an expense", async () => {
    await add("Lunch", "12.5", "Food");
    await add("Bus", "3", "Transport");
    await add("Book", "20", "Other");
    return (await rows()) === 3 && (await page.textContent("#list")).includes("Lunch");
  }],
  ["amount with 2 decimals", async () => (await page.textContent("#list")).includes("12.50")],
  ["total is right", async () => near(await total(), 35.5)],
  ["fields are emptied after an add", async () => (await page.inputValue("#desc")) === "" && (await page.inputValue("#amount")) === ""],
  ["bad input adds nothing and shows an error", async () => {
    await add("", "5");
    await add("Ghost", "-4");
    await add("Zero", "0");
    return (await rows()) === 3 && (await page.textContent("#error")).trim().length > 0;
  }],
  ["filter shows one category and the total follows", async () => {
    await page.selectOption("#filter", { label: "Food" });
    const ok = (await page.locator("#list li:visible").count()) === 1 && near(await total(), 12.5);
    await page.selectOption("#filter", { label: "All" });
    return ok && (await page.locator("#list li:visible").count()) === 3;
  }],
  ["edit changes the same expense", async () => {
    await page.locator("#list li", { hasText: "Bus" }).locator("button.edit").click();
    const loaded = (await page.inputValue("#desc")) === "Bus";
    await page.fill("#amount", "4.25");
    await page.click("#add");
    return loaded && (await rows()) === 3 && near(await total(), 36.75);
  }],
  ["delete removes it", async () => {
    await page.locator("#list li", { hasText: "Book" }).locator("button.delete").click();
    return (await rows()) === 2 && near(await total(), 16.75);
  }],
  ["still there after a reload", async () => {
    await page.reload();
    await page.waitForTimeout(300);
    const saved = await page.evaluate(() => localStorage.getItem("expenses"));
    return (await rows()) === 2 && near(await total(), 16.75) && saved && saved.includes("Lunch");
  }],
  ["chart has a bar per category", async () => {
    const tag = await page.locator("#chart").evaluate((e) => e.tagName.toLowerCase());
    if (tag === "svg") return (await page.locator("#chart rect").count()) >= 2;
    return tag === "canvas" && (await page.locator("#chart").evaluate((c) => {
      const data = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
      const seen = new Set();
      for (let i = 0; i < data.length; i += 4 * 11) seen.add((data[i] << 16) | (data[i + 1] << 8) | data[i + 2] | (data[i + 3] << 24));
      return seen.size >= 2;
    }));
  }],
  ["no script error", async () => errors.length === 0],
]);
fs.mkdirSync(shots, { recursive: true });
await page.screenshot({ path: path.join(shots, "app.png"), fullPage: true }).catch(() => {});
await close();
