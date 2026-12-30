// The check of the five-session app: clicks through the task board up to a session; prints passed/total.
// Each group of checks starts from an empty board, so one broken feature does not hide the next.
import fs from "node:fs";
import path from "node:path";
import { openPage, score } from "./browser.mjs";

const COLUMNS = ["todo", "doing", "done"];

export async function checkBoard(level, work, shots) {
  const total = level * 6; // 5 checks, then 6 per later session, and the script error check
  const files = ["index.html", "style.css", "app.js"];
  if (!files.every((file) => fs.existsSync(path.join(work, file)))) {
    console.log("failed: index.html, style.css or app.js is missing");
    console.log(`0/${total}`);
    return;
  }
  const { page, errors, close } = await openPage(work, "index.html");
  page.setDefaultTimeout(2500);
  const fresh = async () => {
    await page.evaluate(() => localStorage.clear());
    await page.reload();
    await page.waitForTimeout(200);
  };
  const add = async (title, priority, due) => {
    await page.fill("#title", title);
    if (priority) await page.selectOption("#priority", { label: priority });
    if (due) await page.fill("#due", due);
    await page.click("#add");
  };
  const cards = (column) => page.locator(`#${column} li.card:visible`);
  const titles = (column) => cards(column).locator(".title").allTextContents();
  const count = async (column) => parseInt(await page.textContent(`#${column} .count`), 10);
  const card = (title) => page.locator("li.card:visible", { hasText: title });
  const where = async (title) => {
    for (const column of COLUMNS) if ((await titles(column)).some((t) => t.trim() === title)) return column;
    return null;
  };
  const day = (offset) =>
    page.evaluate((n) => {
      const d = new Date();
      d.setDate(d.getDate() + n);
      return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }, offset);
  const same = (a, b) => JSON.stringify(a.map((t) => t.trim())) === JSON.stringify(b);

  const checks = [
    // Session 1
    ["s1 adds cards to Todo", async () => {
      await fresh();
      await add("Write script");
      await add("Record voice");
      return same(await titles("todo"), ["Write script", "Record voice"]) && (await cards("doing").count()) === 0;
    }],
    ["s1 Enter adds a card and the field is emptied", async () => {
      await page.fill("#title", "Edit video");
      await page.press("#title", "Enter");
      return (await cards("todo").count()) === 3 && (await page.inputValue("#title")) === "";
    }],
    ["s1 empty title adds nothing and shows an error", async () => {
      await add("   ");
      return (await cards("todo").count()) === 3 && (await page.textContent("#error")).trim().length > 0;
    }],
    ["s1 counts are right", async () => (await count("todo")) === 3 && (await count("doing")) === 0 && (await count("done")) === 0],
    ["s1 still there after a reload", async () => {
      await page.reload();
      await page.waitForTimeout(200);
      const saved = await page.evaluate(() => localStorage.getItem("board"));
      return (await cards("todo").count()) === 3 && saved && saved.includes("Record voice");
    }],
  ];
  if (level >= 2) checks.push(
    ["s2 right moves a card one column", async () => {
      await fresh();
      await add("Alpha");
      await add("Beta");
      await card("Alpha").locator("button.right").click();
      const first = await where("Alpha");
      await card("Alpha").locator("button.right").click();
      return first === "doing" && (await where("Alpha")) === "done" && (await where("Beta")) === "todo";
    }],
    ["s2 left moves it back", async () => {
      await card("Alpha").locator("button.left").click();
      return (await where("Alpha")) === "doing";
    }],
    ["s2 buttons at the ends are disabled", async () => {
      await card("Alpha").locator("button.right").click();
      return (await card("Beta").locator("button.left").isDisabled()) && (await card("Alpha").locator("button.right").isDisabled());
    }],
    ["s2 edit: Enter saves, Escape keeps", async () => {
      await card("Beta").locator("button.edit").click();
      await page.fill("input.edit-input", "Gamma");
      await page.press("input.edit-input", "Enter");
      const saved = (await where("Gamma")) === "todo" && (await where("Beta")) === null;
      await card("Gamma").locator("button.edit").click();
      await page.fill("input.edit-input", "Nope");
      await page.press("input.edit-input", "Escape");
      return saved && (await where("Gamma")) === "todo" && (await where("Nope")) === null;
    }],
    ["s2 delete removes the card and the counts follow", async () => {
      await add("Delta");
      await card("Gamma").locator("button.delete").click();
      return (await where("Gamma")) === null && (await count("todo")) === 1 && (await count("done")) === 1;
    }],
    ["s2 moves and edits survive a reload", async () => {
      await page.reload();
      await page.waitForTimeout(200);
      return (await where("Alpha")) === "done" && (await where("Delta")) === "todo" && (await where("Gamma")) === null;
    }],
  );
  if (level >= 3) checks.push(
    ["s3 Normal is the default priority, also after an add", async () => {
      await fresh();
      const before = await page.locator("#priority option:checked").textContent();
      await add("Low one", "Low");
      const after = await page.locator("#priority option:checked").textContent();
      return before.trim() === "Normal" && after.trim() === "Normal";
    }],
    ["s3 cards carry their priority class and label", async () => {
      await add("Normal one");
      await add("High one", "High");
      await add("Normal two");
      const high = card("High one");
      return (await high.evaluate((e) => e.classList.contains("prio-high"))) &&
        (await high.locator(".prio").textContent()).trim() === "High" &&
        (await card("Low one").evaluate((e) => e.classList.contains("prio-low"))) &&
        (await card("Normal two").evaluate((e) => e.classList.contains("prio-normal")));
    }],
    ["s3 a column is ordered High, Normal, Low", async () => same(await titles("todo"), ["High one", "Normal one", "Normal two", "Low one"])],
    ["s3 the order holds in another column and after a reload", async () => {
      for (const title of ["Low one", "Normal two", "High one"]) await card(title).locator("button.right").click();
      await page.reload();
      await page.waitForTimeout(200);
      return same(await titles("doing"), ["High one", "Normal two", "Low one"]) && same(await titles("todo"), ["Normal one"]);
    }],
    ["s3 search filters every column, any case", async () => {
      await page.fill("#search", "NORMAL");
      await page.waitForTimeout(150);
      return same(await titles("todo"), ["Normal one"]) && same(await titles("doing"), ["Normal two"]);
    }],
    ["s3 counts follow the search, and an empty search shows all", async () => {
      const filtered = (await count("todo")) === 1 && (await count("doing")) === 1;
      await page.fill("#search", "");
      await page.waitForTimeout(150);
      return filtered && (await count("doing")) === 3 && (await cards("doing").count()) === 3;
    }],
  );
  if (level >= 4) checks.push(
    ["s4 a card shows its date, a card without one shows none", async () => {
      await fresh();
      await add("Late", null, await day(-1));
      await add("Soon", null, await day(1));
      await add("Free");
      return (await card("Late").locator(".due").textContent()).trim() === (await day(-1)) &&
        (await card("Free").locator(".due").count()) === 0 && (await page.inputValue("#due")) === "";
    }],
    ["s4 only a past date is overdue", async () => {
      const is = (title) => card(title).evaluate((e) => e.classList.contains("overdue"));
      return (await is("Late")) && !(await is("Soon")) && !(await is("Free"));
    }],
    ["s4 the summary sentence is exact", async () => (await page.textContent("#summary")).trim() === "3 cards, 0 done, 1 overdue"],
    ["s4 a card in Done is not overdue", async () => {
      await card("Late").locator("button.right").click();
      await card("Late").locator("button.right").click();
      return !(await card("Late").evaluate((e) => e.classList.contains("overdue"))) &&
        (await page.textContent("#summary")).trim() === "3 cards, 1 done, 0 overdue";
    }],
    ["s4 the search does not change the summary", async () => {
      await page.fill("#search", "soon");
      await page.waitForTimeout(150);
      const ok = (await page.textContent("#summary")).trim() === "3 cards, 1 done, 0 overdue";
      await page.fill("#search", "");
      return ok;
    }],
    ["s4 clear done empties the Done column, also after a reload", async () => {
      await page.click("#clear-done");
      await page.reload();
      await page.waitForTimeout(200);
      return (await cards("done").count()) === 0 && (await cards("todo").count()) === 2 &&
        (await page.textContent("#summary")).trim() === "2 cards, 0 done, 0 overdue" &&
        (await card("Soon").locator(".due").textContent()).trim() === (await day(1));
    }],
  );
  if (level >= 5) checks.push(
    ["s5 export writes the board as JSON", async () => {
      await fresh();
      await add("Keep me", "High", await day(-2));
      await add("Me too");
      await card("Me too").locator("button.right").click();
      await page.click("#export");
      const data = await page.inputValue("#data");
      JSON.parse(data);
      return data.includes("Keep me") && data.includes("Me too");
    }],
    ["s5 import brings the exported board back", async () => {
      const data = await page.inputValue("#data");
      await card("Keep me").locator("button.delete").click();
      await card("Me too").locator("button.delete").click();
      await page.fill("#data", data);
      await page.click("#import");
      await page.waitForTimeout(150);
      const keep = card("Keep me");
      return (await where("Keep me")) === "todo" && (await where("Me too")) === "doing" &&
        (await keep.evaluate((e) => e.classList.contains("prio-high") && e.classList.contains("overdue")));
    }],
    ["s5 the imported board is saved", async () => {
      await page.reload();
      await page.waitForTimeout(200);
      return (await where("Me too")) === "doing" && (await page.textContent("#summary")).trim() === "2 cards, 0 done, 1 overdue";
    }],
    ["s5 bad JSON changes nothing and shows an error", async () => {
      await page.fill("#data", "{ not json");
      await page.click("#import");
      await page.waitForTimeout(150);
      return (await where("Keep me")) === "todo" && (await page.textContent("#error")).trim().length > 0;
    }],
    ["s5 the theme button makes the page dark", async () => {
      const light = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
      await page.click("#theme");
      await page.waitForTimeout(400);
      const dark = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
      const sum = (colour) => (colour.match(/\d+/g) || []).slice(0, 3).reduce((a, b) => a + Number(b), 0);
      return (await page.evaluate(() => document.body.classList.contains("dark"))) && light !== dark && sum(dark) < 200;
    }],
    ["s5 the theme is saved and can be switched off", async () => {
      await page.reload();
      await page.waitForTimeout(200);
      const kept = (await page.evaluate(() => document.body.classList.contains("dark"))) &&
        (await page.evaluate(() => localStorage.getItem("theme"))) !== null;
      await page.click("#theme");
      return kept && !(await page.evaluate(() => document.body.classList.contains("dark")));
    }],
  );
  checks.push(["no script error", async () => errors.length === 0]);
  await score(checks);
  fs.mkdirSync(shots, { recursive: true });
  await page.screenshot({ path: path.join(shots, "board.png"), fullPage: true }).catch(() => {});
  await close();
}
