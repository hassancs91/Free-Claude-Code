// Shared check of the motion graphic tasks (T7): one page, a 1280 by 720 stage, frames that change.
import fs from "node:fs";
import path from "node:path";
import { openPage, score } from "./browser.mjs";

export async function checkMotion(words) {
  const [work, shots] = process.argv.slice(2);
  const file = path.join(work, "motion.html");
  const source = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
  const frames = [];
  let opened = null;
  let size = null;
  if (source) {
    try {
      opened = await openPage(work, "motion.html");
      const stage = opened.page.locator("#stage").first();
      const box = await stage.boundingBox();
      size = box && [Math.round(box.width), Math.round(box.height)];
      fs.mkdirSync(shots, { recursive: true });
      let at = 0;
      for (const second of [1, 3.5, 6.5, 8.5]) {
        await opened.page.waitForTimeout((second - at) * 1000);
        at = second;
        const frame = await stage.screenshot();
        frames.push(frame);
        fs.writeFileSync(path.join(shots, `at-${second}s.png`), frame);
      }
    } catch {
      // The checks below report what is missing.
    }
  }
  const lower = source.toLowerCase();
  await score([
    ["file exists", () => source.length > 0],
    ["one file, nothing from the internet", () => source.length > 0 && !/(src|href)\s*=\s*["']?\s*(https?:)?\/\//i.test(source) && !/@import|<img\b/i.test(source)],
    ["stage is 1280 by 720", () => size && size[0] === 1280 && size[1] === 720],
    ["no script error", () => opened && opened.errors.length === 0],
    ["the asked words are there", () => words.every((word) => lower.includes(word.toLowerCase()))],
    ["four frames, all different", () => frames.length === 4 && frames.every((a, i) => frames.every((b, j) => i === j || !a.equals(b)))],
    ["frames are real pictures", () => frames.length === 4 && frames.every((frame) => frame.length > 6000)],
  ]);
  if (opened) await opened.close();
}
