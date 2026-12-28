import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import assert from "node:assert/strict";
const output = "qa";
mkdirSync(output, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.PW_BIN || undefined,
  args: ["--enable-unsafe-swiftshader"],
});
const errors = [];
try {
  const page = await browser.newPage({
    viewport: { width: 1366, height: 768 },
    baseURL: "http://127.0.0.1:" + (process.env.PORT || 3210),
  });
  page.on("pageerror", (e) => {
    console.error(e);
    errors.push(e);
  });
  page.on("console", (m) => {
    if (["warning", "error"].includes(m.type()))
      console.log(m.text().slice(0, 500));
  });
  const shot = async (name) => {
    await page.screenshot({
      path: output + "/" + name + ".jpg",
      quality: 87,
      fullPage: true,
    });
    console.log(
      name,
      await page.evaluate(() => [
        document.documentElement.scrollWidth,
        document.documentElement.scrollHeight,
        document.querySelector("h1")?.innerText,
      ]),
    );
  };
  const btn = (name) =>
    page.getByRole("button", { name, exact: true }).click({ timeout: 20000 });
  await page.goto("/");
  await page.locator('canvas[style*="opacity: 1"]').waitFor({ timeout: 15000 });
  await page.waitForTimeout(750);
  await shot("home");
  await btn("Play with Vic");
  await btn("Pause motion");
  await btn("Start narrated tour");
  await page.waitForFunction(
    () => document.querySelector("audio").currentTime > 0.18,
  );
  await btn("Pause tour");
  await btn("Resume tour");
  await btn("Exit tour");
  await btn("Resume motion");
  for (let j = 1; j <= 7; j++) {
    await page.keyboard.press("ArrowRight");
    await page.waitForTimeout(1750);
    await shot("ch" + j);
    if (j === 1) await btn("Rejection");
    if (j === 2) await btn("Reveal what happened");
    if (j === 6) {
      await btn("Plant a bug");
      await page.waitForTimeout(1200);
      await shot("caught");
    }
  }
  await btn("Restart");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(1300);
  await shot("phone");
  for (const w of [390, 1366]) {
    await page.setViewportSize({ width: w, height: w === 390 ? 844 : 768 });
    for (const route of ["lab", "proof", "video"]) {
      await page.goto("/" + route, { waitUntil: "domcontentloaded" });
      if (route === "lab") await page.getByText("Reveal outcome").waitFor();
      await page.waitForTimeout(500);
      await shot(route + w);
      if (route === "video")
        assert.ok(
          (await page.locator("video").evaluate((v) => v.duration)) > 75,
        );
    }
  }
  assert.equal(errors.length, 0);
  console.log("PASS");
} finally {
  await browser.close();
}
