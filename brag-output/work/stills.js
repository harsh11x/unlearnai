// Render selected timestamps to PNG stills for review.
const fs = require('fs');
const path = require('path');
const { launch, newPage, shutdown, sleep } = require('./cdp');

const times = process.argv.slice(2).map(Number);
const outDir = 'stills';
fs.mkdirSync(outDir, { recursive: true });

(async () => {
  const cdp = await launch({ port: 9334 });
  const page = await newPage(cdp, { width: 1920, height: 1080, dpr: 1 });
  const file = 'file://' + path.resolve('video.html');
  await page.goto(file, { extraWait: 600 });
  await page.evaluate('window.__ready.then(() => true)');
  await sleep(250);
  for (const t of times) {
    await page.evaluate(`window.renderFrame(${t}); true`);
    await sleep(80);
    const buf = await page.screenshot();
    fs.writeFileSync(`${outDir}/t-${t.toFixed(2)}.png`, buf);
    console.log('shot', t);
  }
  await shutdown(cdp);
})();
