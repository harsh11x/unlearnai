// Render the whole timeline to PNG frames.
const fs = require('fs');
const path = require('path');
const { launch, newPage, shutdown, sleep } = require('./cdp');
const TL = require('./timeline.js');

const FPS = TL.fps;
const DUR = TL.duration;
const TOTAL = Math.round(FPS * DUR);
const dpr = Number(process.env.DPR || 1);
const outDir = process.env.OUT || 'frames';
fs.mkdirSync(outDir, { recursive: true });

(async () => {
  const t0 = Date.now();
  const cdp = await launch({ port: 9335, width: 1920, height: 1080 });
  const page = await newPage(cdp, { width: 1920, height: 1080, dpr });
  await page.goto('file://' + path.resolve('video.html'), { extraWait: 500 });
  await page.evaluate('window.__ready.then(() => true)');
  await sleep(300);

  for (let i = 0; i < TOTAL; i++) {
    const t = i / FPS;
    await page.evaluate(`window.renderFrame(${t.toFixed(5)}); true`);
    const buf = await page.screenshot();
    fs.writeFileSync(path.join(outDir, `f_${String(i).padStart(4, '0')}.png`), buf);
    if (i % 60 === 0) {
      const el = (Date.now() - t0) / 1000;
      console.log(`frame ${i}/${TOTAL}  ${el.toFixed(1)}s elapsed`);
    }
  }
  await shutdown(cdp);
  console.log('done', TOTAL, 'frames in', ((Date.now() - t0) / 1000).toFixed(1) + 's');
})();
