/**
 * W2 提示词向导 · UI 模拟操作验证
 * 前置：dev.bat 已启动 (3101 + 8101)
 */
import { chromium } from "playwright";
import fs from "fs";
import path from "path";

const BASE = "http://127.0.0.1:3101";
const OUT_DIR = "<PROJECT_ROOT>/all_docs/qa/evidence/w2/";
const errors = [];

function ok(msg) {
  console.log("PASS", msg);
}

function fail(msg) {
  errors.push(msg);
  console.error("FAIL", msg);
}

fs.mkdirSync(OUT_DIR, { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });

await page.route("**/*", (route) => {
  if (route.request().resourceType() === "font") return route.abort();
  return route.continue();
});

await page.addInitScript(() => {
  localStorage.setItem("xfai_onboarding_done", "done");
  Object.defineProperty(document, "fonts", {
    get: () => ({
      ready: Promise.resolve(),
      status: "loaded",
      check: () => true,
      load: async () => [],
      addEventListener() {},
      removeEventListener() {},
    }),
  });
});

async function shot(name) {
  const cdp = await page.context().newCDPSession(page);
  const { data } = await cdp.send("Page.captureScreenshot", { format: "png", fromSurface: true });
  const file = path.join(OUT_DIR, name);
  fs.writeFileSync(file, Buffer.from(data, "base64"));
  console.log("shot", name);
}

try {
  // 1. 进入创作台
  await page.goto(`${BASE}/studio`, { waitUntil: "domcontentloaded", timeout: 20000 });
  await page.waitForTimeout(1200);

  const wizardTab = page.locator(".compose-box .wizard-h button", { hasText: "向导" });
  const freeTab = page.locator(".compose-box .wizard-h button", { hasText: "自由输入" });

  if (await wizardTab.count()) {
    ok("向导/自由切换栏可见");
  } else {
    fail("未找到向导/自由切换栏");
  }

  await wizardTab.click();
  await page.waitForTimeout(300);

  // 2. 步骤导航 — 点击「风格与用途」
  const step2 = page.locator(".prompt-wizard .wizard-h button", { hasText: "风格与用途" });
  if (await step2.count()) {
    await step2.click();
    await page.waitForTimeout(200);
    ok("步骤 2 可点击切换");
  } else {
    fail("步骤 2 按钮不存在");
  }

  // 回到步骤 1 填主体
  const step1 = page.locator(".prompt-wizard .wizard-h button", { hasText: "画什么" });
  await step1.click();
  await page.waitForTimeout(200);

  const subject = page.locator(".prompt-wizard textarea").first();
  await subject.fill("一只红苹果在木桌上");
  ok("步骤 1 填写主体");

  await shot("SCR-w2-wizard-step1.png");

  // 3. 逐步下一步到预览
  const nextBtn = page.getByRole("button", { name: "下一步" });
  if (!(await nextBtn.isEnabled())) fail("下一步未启用（主体应有值）");
  else ok("下一步已启用");

  await nextBtn.click(); // → 风格
  await page.waitForTimeout(200);
  const styleSelect = page.locator(".prompt-wizard select").first();
  if (await styleSelect.count()) {
    await styleSelect.selectOption({ label: "写实摄影" });
    ok("步骤 2 选择风格");
  }

  await nextBtn.click(); // → 构图
  await page.waitForTimeout(200);
  await nextBtn.click(); // → 色彩
  await page.waitForTimeout(200);

  const extra = page.locator('.prompt-wizard input[placeholder*="不要文字"]');
  if (await extra.count()) {
    await extra.fill("不要文字");
    ok("步骤 4 补充说明");
  }

  await shot("SCR-w2-wizard-step4.png");

  const previewBtn = page.getByRole("button", { name: "预览合成" });
  await previewBtn.click();
  await page.waitForTimeout(1500);

  // 4. 断言预览区
  const promptPre = page.locator(".prompt-wizard pre.readme").first();
  const promptText = (await promptPre.textContent()) || "";
  if (promptText.includes("红苹果") || promptText.includes("apple")) {
    ok(`预览 prompt 含主体 (${promptText.slice(0, 60)}…)`);
  } else {
    fail(`预览 prompt 未含主体: ${promptText.slice(0, 120)}`);
  }

  if (promptText.toLowerCase().includes("photorealistic") || promptText.includes("product")) {
    ok("预览含风格/用途英文增强词");
  } else {
    fail("预览缺少风格增强词");
  }

  await shot("SCR-w2-wizard-preview.png");

  // 5. 填入输入框（不触发生成，避免依赖 Comfy）
  const fillBtn = page.getByRole("button", { name: "填入输入框" });
  await fillBtn.click();
  await page.waitForTimeout(400);

  await freeTab.click();
  await page.waitForTimeout(300);

  const freeTextarea = page.locator(".compose-box textarea").first();
  const filled = (await freeTextarea.inputValue()) || "";
  if (filled.length > 10) {
    ok(`填入自由输入成功 (${filled.slice(0, 50)}…)`);
  } else {
    fail("填入输入框后自由模式为空");
  }

  await shot("SCR-w2-wizard-filled-free.png");

  // 6. API 契约（L1）
  const apiRes = await page.evaluate(async () => {
    const r = await fetch("http://127.0.0.1:8101/api/v1/chat/prompt-wizard/compose", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        subject: "赛博朋克雨夜街道",
        style: "赛博朋克",
        purpose: "海报",
      }),
    });
    return r.json();
  });
  if (apiRes.ok && apiRes.prompt?.includes("cyberpunk")) {
    ok("API compose 返回 cyberpunk prompt");
  } else {
    fail(`API compose 异常: ${JSON.stringify(apiRes).slice(0, 200)}`);
  }
} catch (e) {
  fail(`异常: ${e instanceof Error ? e.message : String(e)}`);
  await shot("SCR-w2-wizard-error.png");
} finally {
  await browser.close();
}

if (errors.length) {
  console.error("\n=== UI SIM FAILED ===");
  errors.forEach((e) => console.error(" -", e));
  process.exit(1);
}

console.log("\n=== UI SIM PASS · W2 提示词向导 ===");
process.exit(0);
