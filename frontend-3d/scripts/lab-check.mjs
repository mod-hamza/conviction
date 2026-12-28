import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import assert from "node:assert/strict";
mkdirSync("qa", { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.PW_BIN || undefined,
});
try {
  const page = await browser.newPage({
    baseURL: "http://127.0.0.1:" + (process.env.PORT || 3210),
    reducedMotion: "reduce",
  });
  page.setDefaultTimeout(14000);
  const errors = [];
  page.on("pageerror", (e) => {
    console.log(e.message);
    errors.push(e.message);
  });
  page.on("console", (m) => {
    if (m.type() === "error") console.log(m.text().slice(0, 250));
  });
  const btn = (name) => page.getByRole("button", { name }).click();
  const show = async (name) => {
    await page.screenshot({
      path: "qa/" + name + ".jpg",
      quality: 88,
      fullPage: true,
    });
    const [w, s] = await page.evaluate(() => [
      innerWidth,
      document.documentElement.scrollWidth,
    ]);
    console.log(name, w, s);
    assert.equal(w, s);
  };
  for (const width of [1366, 390]) {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 768 });
    await page.goto("/lab");
    await page.getByText("Reveal outcome").waitFor();
    await show("lab" + width);
    await btn("Reveal outcome");
    await page
      .getByText(/625.79/)
      .first()
      .waitFor();
    await btn("Previous session");
    assert.equal(
      await page.getByLabel("Trading date").inputValue(),
      "2026-11-27",
    );
    await btn("Factor lab");
    await page.getByText("+23.15%").first().waitFor();
    await btn(/Trend/);
    await page.getByText("+13.26%").first().waitFor();
    await btn("Validation");
    await show("factors" + width);
    await btn("Risk & results");
    await show("risk" + width);
    await btn("Journal");
    await btn("Sealed test");
    await page.getByText("7 closed trades").waitFor();
    await show("journal" + width);
    await page.goto("/proof");
    await page.getByText("No changes detected.").waitFor();
    await btn(/Buy on tomorrow/);
    await page.getByText("Caught in the act.").waitFor();
    await show("proof" + width);
    await page.goto("/video");
    await page.locator("video").evaluate(async (v) => {
      v.muted = true;
      await v.play();
    });
    await page.waitForFunction(
      () => document.querySelector("video").currentTime > 0,
    );
    await show("video" + width);
  }
  assert.deepEqual(errors, []);
  console.log("PASS");
} finally {
  await browser.close();
}
