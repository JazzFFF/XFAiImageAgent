import { chromium } from "playwright";
import fs from "fs";
const outDir = "<PROJECT_ROOT>/all_docs/qa/evidence/m6/";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
await page.route("**/*", (route) => {
  if (route.request().resourceType() === "font") return route.abort();
  return route.continue();
});
await page.addInitScript(() => {
  localStorage.setItem("xfai_onboarding_done", "done");
  Object.defineProperty(document, "fonts", {
    get: () => ({ ready: Promise.resolve(), status: "loaded", check: () => true, load: async () => [], addEventListener() {}, removeEventListener() {} }),
  });
});
const base = "http://127.0.0.1:3101";
const shots = [
  ["/health", "SCR-12-health.png"],
  ["/onboarding", "SCR-06-onboarding.png"],
  ["/projects", "SCR-07-projects.png"],
  ["/about", "SCR-13-about.png"],
  ["/states", "SCR-09-states.png"],
];
for (const [path, file] of shots) {
  await page.goto(base + path, { waitUntil: "domcontentloaded", timeout: 20000 });
  await page.waitForTimeout(800);
  const cdp = await page.context().newCDPSession(page);
  const { data } = await cdp.send("Page.captureScreenshot", { format: "png", fromSurface: true });
  fs.writeFileSync(outDir + file, Buffer.from(data, "base64"));
  console.log("ok", file);
}
await browser.close();
