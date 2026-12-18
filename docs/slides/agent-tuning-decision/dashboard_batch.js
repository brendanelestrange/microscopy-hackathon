const { chromium } = require('playwright');
const OUT = process.argv[2];
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  await p.goto('http://localhost:8599/', { waitUntil: 'domcontentloaded' });
  const sb = p.locator('[data-testid="stSidebar"]');
  await sb.waitFor({ timeout: 30000 }); await p.waitForTimeout(3000);
  // 1. challenge
  const sel = sb.locator('[data-testid="stSelectbox"]').first();
  await sel.click(); await p.waitForTimeout(500);
  const opts = await p.locator('[role="option"]').allInnerTexts();
  console.log('options:', opts.slice(0, 20));
  const want = opts.find(o => /grating/i.test(o) && /pitch/i.test(o));
  await p.locator('[role="option"]', { hasText: want }).first().click();
  await p.waitForTimeout(1500);
  // 2. seed
  const seed = sb.locator('input[type="number"]').first();
  console.log('seed now', await seed.inputValue());
  await seed.fill('1'); await seed.press('Enter'); await p.waitForTimeout(1500);
  await p.screenshot({ path: OUT + '/before-run.png' });
  await sb.getByRole('button', { name: 'Test on 4 samples' }).click();
  // wait for 4 runs: poll History rows by waiting a while
  await p.waitForTimeout(60000);
  await p.screenshot({ path: OUT + '/after-batch.png' });
  console.log((await p.locator('[data-testid="stMain"]').innerText()).slice(0, 2500));
  await b.close();
})();
