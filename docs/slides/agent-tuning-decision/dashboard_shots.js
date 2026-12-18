const { chromium } = require('playwright');
const [OUT, KEY] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const go = async (q) => {
    await p.goto('http://localhost:8599/' + q, { waitUntil: 'domcontentloaded' });
    const sb = p.locator('[data-testid="stSidebar"]'); await sb.waitFor({ timeout: 30000 }); await p.waitForTimeout(3500);
    await sb.locator('[data-testid="stSelectbox"]').first().click(); await p.waitForTimeout(400);
    await p.locator('[role="option"]', { hasText: 'um-pic-grating-pitch' }).first().click(); await p.waitForTimeout(2500);
  };
  await go(`?trace=${encodeURIComponent(KEY)}&view=Run`);
  await p.mouse.move(1435, 895); await p.waitForTimeout(600); await p.screenshot({ path: OUT + '/run-top.png' });
  await p.mouse.move(900, 500); await p.waitForTimeout(200);
  for (let i = 0; i < 5; i++) { await p.mouse.wheel(0, 100); await p.waitForTimeout(150); }
  await p.waitForTimeout(1500);
  await p.mouse.move(1435, 895); await p.waitForTimeout(600); await p.screenshot({ path: OUT + '/run-steps.png' });
  for (let i = 0; i < 8; i++) { await p.mouse.wheel(0, 100); await p.waitForTimeout(150); }
  await p.waitForTimeout(1500);
  await p.mouse.move(1435, 895); await p.waitForTimeout(600); await p.screenshot({ path: OUT + '/run-chart.png' });
  await go('?view=History');
  await p.mouse.move(1435, 895); await p.waitForTimeout(600); await p.screenshot({ path: OUT + '/history.png' });
  await b.close();
})();
