// Check this task: node check.mjs <work folder> <folder for the screenshot>. Prints passed/total.
import fs from "node:fs";
import path from "node:path";
import { openPage, score } from "../shared/browser.mjs";

const [work, shots] = process.argv.slice(2);
const file = path.join(work, "scene.html");
const source = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
let opened = null;
let first = null;
let second = null;
let colours = 0;
let size = null;
if (source) {
  try {
    opened = await openPage(work, "scene.html");
    await opened.page.waitForTimeout(1200);
    const canvas = opened.page.locator("canvas").first();
    size = await canvas.evaluate((c) => [c.width, c.height]);
    colours = await canvas.evaluate((c) => {
      const copy = document.createElement("canvas");
      copy.width = c.width;
      copy.height = c.height;
      const pen = copy.getContext("2d");
      pen.drawImage(c, 0, 0);
      const data = pen.getImageData(0, 0, c.width, c.height).data;
      const seen = new Set();
      for (let i = 0; i < data.length; i += 4 * 37) seen.add((data[i] << 16) | (data[i + 1] << 8) | data[i + 2]);
      return seen.size;
    });
    first = await canvas.screenshot();
    await opened.page.waitForTimeout(1500);
    second = await canvas.screenshot();
    fs.mkdirSync(shots, { recursive: true });
    fs.writeFileSync(path.join(shots, "scene.png"), second);
  } catch {
    // The checks below report what is missing.
  }
}
await score([
  ["file exists", () => source.length > 0],
  ["one file, nothing from the internet", () => source.length > 0 && !/(src|href)\s*=\s*["']?\s*(https?:)?\/\//i.test(source) && !/@import|<img\b/i.test(source)],
  ["canvas at least 800 by 450", () => size && size[0] >= 800 && size[1] >= 450],
  ["uses requestAnimationFrame", () => /requestAnimationFrame/.test(source)],
  ["no script error", () => opened && opened.errors.length === 0],
  ["picture is not blank", () => colours >= 12],
  ["picture moves", () => first && second && !first.equals(second)],
]);
if (opened) await opened.close();
