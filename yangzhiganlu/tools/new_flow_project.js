const { chromium } = require('playwright-core');
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

(async () => {
  const b = await chromium.connectOverCDP('http://127.0.0.1:9333');
  const ctx = b.contexts()[0];
  const p = await ctx.newPage();
  await p.goto('https://flow.google.com/?hl=en', { waitUntil: 'domcontentloaded' });
  await sleep(7000);
  // Click 'New project' button
  const np = p.locator('button', { hasText: /New project/i }).first();
  if (await np.count()) {
    await np.click();
  } else {
    const projs = p.getByText('Projects', { exact: true });
    if (await projs.count()) { await projs.first().click(); await sleep(2000); }
    await p.locator('button', { hasText: /New project/i }).first().click();
  }
  for (let i = 0; i < 30; i++) {
    await sleep(1000);
    const u = p.url();
    const m = /flow\.google\.com\/project\/([0-9a-f-]{20,})/i.exec(u);
    if (m) {
      console.log('NEW_FLOW_PROJECT=' + m[1]);
      process.exit(0);
    }
  }
  console.log('FINAL_URL=' + p.url());
  process.exit(1);
})();
