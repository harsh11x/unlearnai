// Synthesise the score + sound design for the remap brag video.
// 48 kHz stereo, 20.0 s, 120 BPM, A minor. Everything is generated here.
const fs = require('fs');
const TL = require('./timeline.js');

const SR = 48000;
const DUR = TL.duration;
const N = Math.round(SR * DUR);
const BEAT = TL.beat;

let seed = 1337;
function rnd() { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }

const L = new Float64Array(N), R = new Float64Array(N);     // dry
const SL = new Float64Array(N), SRB = new Float64Array(N);   // reverb send
const idx = t => Math.round(t * SR);

function add(buf, i, v) { if (i >= 0 && i < N) buf[i] += v; }

// soft saturation
const sat = (x, d = 1.4) => Math.tanh(x * d) / Math.tanh(d);

function pan(gain, p) { // p: -1 left .. 1 right
  const a = (p + 1) * Math.PI / 4;
  return [gain * Math.cos(a) * 1.414, gain * Math.sin(a) * 1.414];
}

function place(i, sL, sR, send = 0.15) {
  add(L, i, sL); add(R, i, sR);
  add(SL, i, sL * send); add(SRB, i, sR * send);
}

// ---------------- instruments ----------------
function kick(t, gain = 0.5, panPos = 0) {
  const i0 = idx(t), len = Math.round(0.42 * SR);
  const [gl, gr] = pan(gain, panPos);
  let ph = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    const f = 118 * Math.exp(-x * 26) + 44;
    ph += 2 * Math.PI * f / SR;
    const env = Math.exp(-x * 7.5) * (1 - Math.exp(-x * 380));
    const click = x < 0.006 ? (rnd() - 0.5) * 0.5 * (1 - x / 0.006) : 0;
    const v = (Math.sin(ph) * env + click) * 0.9;
    place(i0 + k, v * gl, v * gr, 0.05);
  }
}

function sub(t, freq, dur, gain = 0.28) {
  const i0 = idx(t), len = Math.round(dur * SR);
  let ph = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    if (k === 0) ph = 0;
    ph += 2 * Math.PI * freq / SR;
    const env = Math.min(1, x / 0.02) * Math.exp(-x * 2.2) * Math.min(1, (dur - x) / 0.05);
    const v = Math.sin(ph) * env * gain;
    place(i0 + k, v, v, 0.08);
  }
}

function hat(t, gain = 0.05) {
  const i0 = idx(t), len = Math.round(0.06 * SR);
  let lp = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    const n = rnd() * 2 - 1;
    lp += 0.55 * (n - lp);
    const hp = n - lp;
    const env = Math.exp(-x * 90);
    const v = hp * env * gain;
    place(i0 + k, v * 0.9, v, 0.05);
  }
}

// warm pad voice: two detuned sines + octave, slow attack
function pad(t, freqs, dur, gain = 0.13, send = 0.55) {
  const i0 = idx(t), len = Math.round(dur * SR);
  const voices = [];
  freqs.forEach(f => {
    voices.push({ f: f * 0.9985, p: rnd() * 6.28, a: 1.0 });
    voices.push({ f: f * 1.0015, p: rnd() * 6.28, a: 0.85 });
    voices.push({ f: f * 2, p: rnd() * 6.28, a: 0.16 });
  });
  let lpL = 0, lpR = 0, hpL = 0, hpR = 0;
  const hpA = 1 - Math.exp(-2 * Math.PI * 115 / SR);
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    const atk = Math.min(1, x / 0.55);
    const rel = Math.min(1, (dur - x) / 0.7);
    const env = atk * atk * rel;
    let l = 0, r = 0;
    for (const v of voices) {
      const s = Math.sin(2 * Math.PI * v.f * x + v.p) * v.a;
      l += s * (1 - (v.p / 12) % 0.5);
      r += s * (0.5 + (v.p / 12) % 0.5);
    }
    lpL += 0.075 * (l - lpL);
    lpR += 0.075 * (r - lpR);
    // keep the sub-bass lane clear for kick + bass
    hpL += hpA * (lpL - hpL);
    hpR += hpA * (lpR - hpR);
    const g = gain * env / voices.length * 2.2;
    place(i0 + k, (lpL - hpL) * g, (lpR - hpR) * g, send);
  }
}

function pluck(t, freq, gain = 0.12, p = 0) {
  const i0 = idx(t), len = Math.round(0.9 * SR);
  const [gl, gr] = pan(gain, p);
  let ph1 = 0, ph2 = 0, ph3 = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    ph1 += 2 * Math.PI * freq / SR;
    ph2 += 2 * Math.PI * freq * 2.002 / SR;
    ph3 += 2 * Math.PI * freq * 3.01 / SR;
    const env = Math.exp(-x * 6.5) * (1 - Math.exp(-x * 600));
    const v = (Math.sin(ph1) + 0.25 * Math.sin(ph2) * Math.exp(-x * 8) + 0.1 * Math.sin(ph3) * Math.exp(-x * 14)) * env;
    place(i0 + k, v * gl, v * gr, 0.5);
  }
}

function tick(t, gain = 0.06, p = 0, freq = 1320) {
  const i0 = idx(t), len = Math.round(0.16 * SR);
  const [gl, gr] = pan(gain, p);
  let ph = 0, lp = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    ph += 2 * Math.PI * freq / SR;
    const n = rnd() * 2 - 1;
    lp += 0.35 * (n - lp);
    const body = Math.sin(ph) * Math.exp(-x * 55);
    const click = lp * Math.exp(-x * 320) * 0.55;
    const v = (body + click) * (1 - Math.exp(-x * 900));
    place(i0 + k, v * gl, v * gr, 0.32);
  }
}

function whoosh(t, gain = 0.085, dur = 0.42, up = true) {
  const i0 = idx(t - dur * 0.62), len = Math.round(dur * SR);
  let lpLow = 0, lpHigh = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    const prog = x / dur;
    const sweep = up ? 0.02 + 0.5 * prog : 0.5 - 0.48 * prog;
    const n = rnd() * 2 - 1;
    lpLow += 0.012 * (n - lpLow);
    lpHigh += sweep * (n - lpHigh);
    const band = lpHigh - lpLow;
    const env = Math.sin(Math.PI * Math.min(1, Math.max(0, prog))) ** 2;
    const v = band * env * gain;
    place(i0 + k, v * 0.95, v * 1.0, 0.35);
  }
}

function chime(t, gain = 0.1) {
  [[880, 1], [1318.5, 0.55], [1760, 0.25]].forEach(([f, a], i) => {
    const i0 = idx(t + i * 0.01), len = Math.round(1.4 * SR);
    let ph = 0;
    for (let k = 0; k < len; k++) {
      const x = k / SR;
      ph += 2 * Math.PI * f / SR;
      const env = Math.exp(-x * 3.2) * (1 - Math.exp(-x * 900));
      const v = Math.sin(ph) * env * gain * a;
      place(i0 + k, v * 0.8, v, 0.7);
    }
  });
}

function impact(t, gain = 0.5) {
  kick(t, gain, 0);
  const i0 = idx(t), len = Math.round(1.6 * SR);
  let ph = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    ph += 2 * Math.PI * (55 - 8 * Math.min(1, x)) / SR;
    const env = Math.exp(-x * 2.4);
    const v = Math.sin(ph) * env * gain * 0.5;
    place(i0 + k, v, v, 0.5);
  }
  whoosh(t + 0.01, 0.1, 0.55, false);
}

// ---------------- score ----------------
const A2 = 110, C3 = 130.81, E3 = 164.81, G3 = 196, F2 = 87.31, B2 = 123.47, D3 = 146.83;
const chords = [
  { t: 0.0,  freqs: [A2, C3, E3], bass: 55 },        // Am
  { t: 5.0,  freqs: [F2, A2, C3], bass: 43.65 },     // F
  { t: 10.5, freqs: [C3, E3, G3], bass: 65.41 },     // C
  { t: 15.0, freqs: [G3, B2, D3], bass: 49 },        // G
  { t: 17.2, freqs: [A2, C3, E3], bass: 55 },        // Am
];
chords.forEach((c, i) => {
  const next = chords[i + 1] ? chords[i + 1].t : DUR;
  const dur = Math.min(next - c.t + 0.9, DUR - c.t);
  pad(c.t, c.freqs, dur, i === 0 ? 0.10 : 0.115, 0.6);
});

// kick: 4-on-the-floor, airy, until the outro
for (let t = 0; t < 14.98; t += BEAT) {
  const inBreak = t >= 10.30 && t < 10.55;
  if (inBreak) continue;
  const accent = (Math.round(t / BEAT) % 4 === 0) ? 1 : 0.72;
  kick(t, 0.30 * accent * (t < 2.5 ? 0.8 : 1), 0);
}
impact(15.0, 0.36);

// sub bass on the offbeat eighths
for (let t = 0.25; t < 14.9; t += BEAT) {
  const c = chords.slice().reverse().find(x => x.t <= t + 0.001) || chords[0];
  const accent = (t % 1 === 0.25) ? 1.0 : 0.58;
  sub(t, c.bass * 2, 0.20, 0.10 * accent);
}
sub(15.4, 98, 0.7, 0.09);
sub(17.3, 110, 1.4, 0.08);

// hats on the offbeats once the product is on screen
for (let t = 5.25; t < 14.9; t += BEAT) hat(t, 0.030);

// pluck motif at each cut
[[2.62, 440], [3.12, 523.25], [5.06, 349.23], [5.56, 440], [10.55, 523.25], [11.05, 659.25],
 [15.12, 392], [15.62, 523.25], [17.35, 880]].forEach(([t, f], i) => {
  pluck(t, f, 0.105, (i % 2 ? 0.25 : -0.25));
});

// ---------------- sound design ----------------
// whooshes into each cut
TL.cuts.forEach((t, i) => whoosh(t, i === 3 ? 0.09 : 0.075, 0.5, true));

// ambient node deletions behind the headline
TL.ambient.forEach((t, i) => {
  for (let j = 0; j < 3; j++) tick(t + j * 0.07, 0.022, (rnd() - 0.5) * 1.2, 1320 * (1 + j * 0.12));
});

// sandbox clicks, panned across the network
const clickTimes = [...TL.clicks, ...TL.autoDeletes];
clickTimes.forEach((t, i) => {
  tick(t, 0.055, -0.55 + (i / (clickTimes.length - 1)) * 1.1, 1320);
  // tiny mechanical thunk under each erase
  sub(t, 110, 0.08, 0.05);
});
tick(TL.autoClick, 0.07, -0.2, 990);
// auto-erase burst: a quick flurry up the keyboard
TL.autoDeletes.forEach((t, i) => tick(t, 0.03, 0.3, 1760 + i * 110));

// rails snapping into place
tick(TL.bars[0], 0.03, 0.1, 880);
chime(TL.stamp, 0.075);

// numbers landing in scene 4
TL.statTicks.forEach((t, i) => { tick(t, 0.045, -0.4 + i * 0.4, 880 * (1 + i * 0.25)); });
// models ticking in along the strip
for (let i = 0; i < 6; i++) tick(11.9 + i * 0.13, 0.022, -0.6 + i * 0.24, 1760);

// riser into the outro
(() => {
  const t0 = 13.9, t1 = 15.05;
  const i0 = idx(t0), len = idx(t1) - i0;
  let lp = 0, ph = 0;
  for (let k = 0; k < len; k++) {
    const x = k / SR;
    const prog = k / len;
    const n = rnd() * 2 - 1;
    lp += (0.03 + 0.35 * prog) * (n - lp);
    ph += 2 * Math.PI * (220 + 660 * prog * prog) / SR;      const env = Math.pow(prog, 2.2) * 0.9;
    const v = (lp * 0.55 + Math.sin(ph) * 0.35) * env * 0.04;
    place(i0 + k, v * 0.9, v, 0.4);
  }
})();

// ---------------- reverb (Schroeder) ----------------
function reverb(input, outL, outR, offset) {
  const combs = [1687, 1601, 2053, 2251].map(d => ({
    buf: new Float64Array(d + offset), i: 0, lp: 0,
  }));
  const aps = [556, 441].map(d => ({ buf: new Float64Array(d + offset), i: 0 }));
  const feedback = 0.80, damp = 0.30;
  for (let k = 0; k < N; k++) {
    const x = input[k];
    let acc = 0;
    for (const c of combs) {
      const y = c.buf[c.i];
      c.lp = y * (1 - damp) + c.lp * damp;
      c.buf[c.i] = x * 0.25 + c.lp * feedback;
      if (++c.i >= c.buf.length) c.i = 0;
      acc += y;
    }
    for (const a of aps) {
      const b = a.buf[a.i];
      const y = -acc * 0.5 + b;
      a.buf[a.i] = acc + b * 0.5;
      if (++a.i >= a.buf.length) a.i = 0;
      acc = y;
    }
    outL[k] += acc;
  }
}
const wetL = new Float64Array(N), wetR = new Float64Array(N);
reverb(SL, wetL, wetR, 0);
reverb(SRB, wetR, wetL, 37);
// note: reverb writes are independent buffers; combine below

// ---------------- master ----------------
const outL = new Float64Array(N), outR = new Float64Array(N);
let peak = 0;
for (let k = 0; k < N; k++) {
  const t = k / SR;
  let l = L[k] + wetL[k] * 0.34;
  let r = R[k] + wetR[k] * 0.34;
  // gentle high-shelf-ish smoothing
  l = sat(l * 0.9, 1.15);
  r = sat(r * 0.9, 1.15);
  // fades
  const fadeIn = Math.min(1, t / 0.02);
  const fadeOut = Math.min(1, (DUR - t) / 0.55);
  l *= fadeIn * fadeOut; r *= fadeIn * fadeOut;
  outL[k] = l; outR[k] = r;
  peak = Math.max(peak, Math.abs(l), Math.abs(r));
}
const g = 0.89 / (peak || 1);
const buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVE', 8);
buf.write('fmt ', 12); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20);
buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28);
buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34);
buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
for (let k = 0; k < N; k++) {
  const l = Math.max(-1, Math.min(1, outL[k] * g));
  const r = Math.max(-1, Math.min(1, outR[k] * g));
  buf.writeInt16LE(Math.round(l * 32767), 44 + k * 4);
  buf.writeInt16LE(Math.round(r * 32767), 46 + k * 4);
}
fs.writeFileSync('brag-master.wav', buf);
console.log('wrote brag-master.wav', (N / SR).toFixed(2) + 's', 'peak gain', g.toFixed(3));
