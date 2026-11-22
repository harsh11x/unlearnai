const fs = require('fs');
const { launch, newPage, shutdown, sleep } = require('./cdp');

(async () => {
  const url = process.argv[2] || 'https://remapstudios.com';
  const outDir = process.argv[3] || 'shots';
  fs.mkdirSync(outDir, { recursive: true });
  const cdp = await launch({ port: 9333 });
  const page = await newPage(cdp, { width: 1920, height: 1080 });
  await page.goto(url, { extraWait: 2500 });
  // dismiss cookie banners / overlays
  await page.evaluate(`(() => {
    const kill = ['[id*=cookie]','[class*=cookie]','[id*=consent]','[class*=consent]','[aria-label*=cookie i]'];
    kill.forEach(sel => document.querySelectorAll(sel).forEach(el => { try { el.remove(); } catch(e){} }));
  })()`);
  const height = await page.evaluate('document.body.scrollHeight');
  console.log('page height', height);
  const step = 900;
  let i = 0;
  for (let y = 0; y < height; y += step) {
    await page.evaluate(`window.scrollTo(0, ${y}); new Promise(r => setTimeout(r, 700))`);
    const buf = await page.screenshot();
    fs.writeFileSync(`${outDir}/scroll-${String(i).padStart(2, '0')}-${y}.png`, buf);
    i++;
    if (i > 22) break;
  }
  await shutdown(cdp);
  console.log('wrote', i, 'shots');
})();
