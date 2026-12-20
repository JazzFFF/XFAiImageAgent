import { chromium } from "playwright";
import fs from "fs";
const outDir = "<PROJECT_ROOT>/all_docs/qa/evidence/m6/";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
await page.route("**/*", (route) => {
  if (route.request().resourceType() === "font") return route.abort();
  return route.continue();
});
await page.addInitScript(() => localStorage.setItem("xfai_onboarding_done", "done"));
await page.goto("http://127.0.0.1:3101/health", { waitUntil: "domcontentloaded" });
await page.waitForSelector("table.data tbody tr td", { timeout: 20000 });
await page.waitForFunction(() => {
  const t = document.querySelector("table.data tbody")?.innerText || "";
  return t.includes("Comfy") || t.includes("库根") || t.includes("公网");
}, { timeout: 25000 });
await page.waitForTimeout(500);
const cdp = await page.context().newCDPSession(page);
const { data } = await cdp.send("Page.captureScreenshot", { format: "png", fromSurface: true });
fs.writeFileSync(outDir + "SCR-12-health.png", Buffer.from(data, "base64"));
console.log("health ok");
// empty projects visual: go to new then back - optional empty via filter nonsense
await page.goto("http://127.0.0.1:3101/projects", { waitUntil: "domcontentloaded" });
await page.fill('input[placeholder="搜索项目…"]', "__none_m6__");
await page.click("text=搜索");
await page.waitForTimeout(1000);
const cdp2 = await page.context().newCDPSession(page);
const shot2 = await cdp2.send("Page.captureScreenshot", { format: "png", fromSurface: true });
fs.writeFileSync(outDir + "SCR-07c-projects-empty-search.png", Buffer.from(shot2.data, "base64"));
console.log("empty search ok");
await browser.close();
