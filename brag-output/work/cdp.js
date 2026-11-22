// Minimal CDP driver: launch Chrome, navigate, evaluate, screenshot.
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

async function waitForPort(port, timeoutMs = 20000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (r.ok) return await r.json();
    } catch (e) {}
    await sleep(150);
  }
  throw new Error('Chrome debug port did not open');
}

class CDP {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    this.events = [];
    ws.addEventListener('message', (ev) => {
      let msg;
      try { msg = JSON.parse(ev.data); } catch (e) { return; }
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
      } else if (msg.method) {
        this.events.push(msg);
      }
    });
  }
  send(method, params = {}, sessionId) {
    const id = ++this.id;
    const payload = { id, method, params };
    if (sessionId) payload.sessionId = sessionId;
    this.ws.send(JSON.stringify(payload));
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      setTimeout(() => {
        if (this.pending.has(id)) { this.pending.delete(id); reject(new Error('timeout: ' + method)); }
      }, 120000);
    });
  }
}

async function launch({ port = 9333, width = 1920, height = 1080, profile } = {}) {
  const userDataDir = profile || fs.mkdtempSync(path.join(os.tmpdir(), 'cdp-prof-'));
  const args = [
    '--headless=new', '--disable-gpu', '--hide-scrollbars',
    '--no-first-run', '--no-default-browser-check',
    '--allow-file-access-from-files',
    '--force-color-profile=srgb',
    '--font-render-hinting=none',
    '--disable-lcd-text',
    `--remote-debugging-port=${port}`,
    `--window-size=${width},${height}`,
    `--user-data-dir=${userDataDir}`,
    'about:blank',
  ];
  const proc = spawn(CHROME, args, { stdio: ['ignore', 'pipe', 'pipe'] });
  proc.stderr.on('data', () => {});
  const version = await waitForPort(port);
  const ws = new WebSocket(version.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.addEventListener('open', res); ws.addEventListener('error', rej); });
  const cdp = new CDP(ws);
  cdp.proc = proc;
  cdp.userDataDir = userDataDir;
  return cdp;
}

async function newPage(cdp, { width = 1920, height = 1080, dpr = 1 } = {}) {
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
  const page = {
    targetId, sessionId,
    send: (m, p) => cdp.send(m, p, sessionId),
    async setViewport(w, h, deviceScaleFactor = dpr) {
      await page.send('Emulation.setDeviceMetricsOverride', {
        width: w, height: h, deviceScaleFactor, mobile: false,
      });
    },
    async goto(url, { waitUntil = 'load', extraWait = 500 } = {}) {
      const loaded = new Promise((resolve) => {
        const check = setInterval(() => {
          const idx = cdp.events.findIndex(e => e.method === 'Page.loadEventFired');
          if (idx >= 0) { cdp.events.splice(0, idx + 1); clearInterval(check); resolve(); }
        }, 50);
        setTimeout(() => { clearInterval(check); resolve(); }, 30000);
      });
      await page.send('Page.enable');
      await page.send('Page.navigate', { url });
      if (waitUntil === 'load') await loaded;
      await sleep(extraWait);
    },
    async evaluate(expression, opts = {}) {
      const res = await page.send('Runtime.evaluate', {
        expression, returnByValue: true, awaitPromise: true,
        ...opts,
      });
      if (res.exceptionDetails) throw new Error(res.exceptionDetails.text + ' ' + JSON.stringify(res.exceptionDetails.exception && res.exceptionDetails.exception.description));
      return res.result.value;
    },
    async screenshot(clip) {
      const params = { format: 'png', captureBeyondViewport: false };
      if (clip) params.clip = { ...clip, scale: 1 };
      const { data } = await page.send('Page.captureScreenshot', params);
      return Buffer.from(data, 'base64');
    },
    async close() {
      try { await cdp.send('Target.closeTarget', { targetId }); } catch (e) {}
    },
  };
  await page.setViewport(width, height);
  return page;
}

async function shutdown(cdp) {
  try { await cdp.send('Browser.close'); } catch (e) {}
  try { cdp.ws.close(); } catch (e) {}
  try { cdp.proc.kill('SIGKILL'); } catch (e) {}
}

module.exports = { launch, newPage, shutdown, sleep };
