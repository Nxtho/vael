// Vael soundscape: everything is synthesised live with Web Audio, no sound files.
// Starts silent; the browser only allows audio after a click, so it's switched on from the Sound button.

let ctx = null, master, musicBus, sfxBus, ambBus, reverb, on = false;
const state = {night: 0, wind: 1, spin: 0, bee: 0, section: 0};
const rand = (a, b) => a + Math.random() * (b - a);

function impulse(sec = 2.6, decay = 2.8) {
  const len = ctx.sampleRate * sec, b = ctx.createBuffer(2, len, ctx.sampleRate);
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, decay); }
  return b;
}
function noiseBuffer(sec = 4) {   // pink-ish noise loop
  const len = ctx.sampleRate * sec, b = ctx.createBuffer(1, len, ctx.sampleRate), d = b.getChannelData(0);
  let b0 = 0, b1 = 0, b2 = 0;
  for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; b0 = .99765 * b0 + w * .099; b1 = .963 * b1 + w * .2965; b2 = .57 * b2 + w * 1.0526; d[i] = (b0 + b1 + b2 + w * .1848) * .2; }
  return b;
}
const env = (g, t, a, peak, d, sustain = 0) => { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(Math.max(sustain, .0001), t + a + d); };

function init() {
  ctx = new (window.AudioContext || window.webkitAudioContext)();
  master = ctx.createGain(); master.gain.value = 0;
  const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -16; comp.ratio.value = 3;
  master.connect(comp).connect(ctx.destination);
  reverb = ctx.createConvolver(); reverb.buffer = impulse();
  const revGain = ctx.createGain(); revGain.gain.value = .32; reverb.connect(revGain).connect(master);
  musicBus = ctx.createGain(); musicBus.gain.value = .5; musicBus.connect(master); musicBus.connect(reverb);
  sfxBus = ctx.createGain(); sfxBus.gain.value = .8; sfxBus.connect(master); sfxBus.connect(reverb);
  ambBus = ctx.createGain(); ambBus.gain.value = .7; ambBus.connect(master);
  buildAmbience(); startMusic(); scheduleCritters();
}

/* ---------------- ambience: wind, sword whoosh, bee buzz ---------------- */
let windGain, windFilter, whooshGain, whooshFilter, beeGain, beeOsc, cricketGain;
function buildAmbience() {
  const nb = noiseBuffer();
  const loop = () => { const s = ctx.createBufferSource(); s.buffer = nb; s.loop = true; s.start(); return s; };
  windFilter = ctx.createBiquadFilter(); windFilter.type = 'bandpass'; windFilter.frequency.value = 500; windFilter.Q.value = .6;
  windGain = ctx.createGain(); windGain.gain.value = 0;
  loop().connect(windFilter).connect(windGain).connect(ambBus);
  whooshFilter = ctx.createBiquadFilter(); whooshFilter.type = 'bandpass'; whooshFilter.Q.value = 1.4; whooshFilter.frequency.value = 600;
  whooshGain = ctx.createGain(); whooshGain.gain.value = 0;
  loop().connect(whooshFilter).connect(whooshGain).connect(sfxBus);
  // bees: two detuned saws through a lowpass with a wobble
  beeGain = ctx.createGain(); beeGain.gain.value = 0;
  const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 900; lp.Q.value = 2;
  [196, 201].forEach(f => { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.connect(lp); o.start(); if (!beeOsc) beeOsc = o; });
  const trem = ctx.createOscillator(), tremG = ctx.createGain(); trem.frequency.value = 23; tremG.gain.value = .35; trem.connect(tremG).connect(beeGain.gain); trem.start();
  lp.connect(beeGain).connect(ambBus);
  cricketGain = ctx.createGain(); cricketGain.gain.value = 0; cricketGain.connect(ambBus);
}

/* ---------------- critters: birdsong by day, crickets by night ---------------- */
function chirp(t, base) {
  const o = ctx.createOscillator(), g = ctx.createGain(), n = 2 + Math.floor(rand(0, 4));
  o.type = 'sine'; o.connect(g).connect(ambBus);
  const p = ctx.createStereoPanner(); g.disconnect(); g.connect(p).connect(ambBus); p.pan.value = rand(-.8, .8);
  g.gain.setValueAtTime(0, t);
  for (let i = 0; i < n; i++) {
    const s = t + i * rand(.09, .14), f = base * rand(.9, 1.25);
    o.frequency.setValueAtTime(f, s); o.frequency.exponentialRampToValueAtTime(f * rand(1.3, 1.8), s + .05); o.frequency.exponentialRampToValueAtTime(f * .9, s + .08);
    g.gain.linearRampToValueAtTime(.07, s + .01); g.gain.linearRampToValueAtTime(0, s + .085);
  }
  o.start(t); o.stop(t + n * .15 + .1);
}
function cricket(t) {
  const o = ctx.createOscillator(), g = ctx.createGain(), p = ctx.createStereoPanner();
  o.frequency.value = rand(4200, 4800); p.pan.value = rand(-1, 1); o.connect(g).connect(p).connect(cricketGain);
  g.gain.setValueAtTime(0, t);
  for (let i = 0; i < 3; i++) { const s = t + i * .06; g.gain.linearRampToValueAtTime(.05, s + .005); g.gain.linearRampToValueAtTime(0, s + .04); }
  o.start(t); o.stop(t + .25);
}
function scheduleCritters() {
  setInterval(() => {
    if (!on) return; const t = ctx.currentTime + .05;
    if (Math.random() < .55 * (1 - state.night)) chirp(t, rand(2400, 3800));
    if (state.night > .2) for (let i = 0; i < 3; i++) if (Math.random() < state.night * .7) cricket(t + rand(0, .9));
  }, 900);
}

/* ---------------- music: a little music box over soft pads ---------------- */
const NOTE = n => 440 * Math.pow(2, (n - 69) / 12);
const CHORDS = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]];     // C, Am, F, G
const SCALE = [0, 2, 4, 7, 9];                                               // pentatonic
function pluck(t, midi, vel = .18, dest = musicBus) {
  const f = NOTE(midi), o1 = ctx.createOscillator(), o2 = ctx.createOscillator(), g = ctx.createGain(), g2 = ctx.createGain();
  o1.type = 'sine'; o2.type = 'sine'; o1.frequency.value = f; o2.frequency.value = f * 3.01; g2.gain.value = .25;
  o1.connect(g); o2.connect(g2).connect(g); g.connect(dest);
  env(g, t, .004, vel, 1.6);
  o1.start(t); o2.start(t); o1.stop(t + 1.8); o2.stop(t + 1.8);
}
function pad(t, chord, len) {
  const g = ctx.createGain(), lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 700 - state.night * 300;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.035, t + 1.2); g.gain.linearRampToValueAtTime(0, t + len + .6);
  lp.connect(g).connect(musicBus);
  chord.forEach(n => [-6, 6].forEach(d => { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = NOTE(n - 12); o.detune.value = d; o.connect(lp); o.start(t); o.stop(t + len + .7); }));
}
let nextBar = 0, bar = 0, last = 72;
function startMusic() {
  nextBar = ctx.currentTime + .3;
  setInterval(() => {
    if (!on) return;
    while (nextBar < ctx.currentTime + 1.5) {
      const beat = 60 / (84 - state.night * 18), chord = CHORDS[bar % 4], len = beat * 4;
      pad(nextBar, chord, len);
      pluck(nextBar, chord[0] - 12, .12);
      for (let i = 0; i < 8; i++) {
        if (Math.random() < (.35 + (1 - state.night) * .35)) {
          const step = Math.floor(rand(-2, 3)); let deg = SCALE.indexOf((last - 60) % 12);
          deg = deg < 0 ? 0 : deg; const oct = Math.floor((last - 60) / 12);
          let nd = deg + step, no = oct; if (nd < 0) { nd += 5; no--; } if (nd > 4) { nd -= 5; no++; }
          no = Math.max(0, Math.min(1, no)); last = 72 + no * 12 + SCALE[nd] - 12;
          pluck(nextBar + i * beat / 2 + rand(0, .012), last, .1 + Math.random() * .06);
        }
      }
      nextBar += len; bar++;
    }
  }, 250);
}

/* ---------------- one-shots ---------------- */
function chime(base = 79) { if (!on) return; const t = ctx.currentTime; [0, 4, 7, 12].forEach((s, i) => pluck(t + i * .07, base + s, .16, sfxBus)); }
function tink() {
  if (!on) return; const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'triangle'; o.frequency.setValueAtTime(rand(1900, 2600), t); o.frequency.exponentialRampToValueAtTime(1400, t + .08);
  o.connect(g).connect(sfxBus); env(g, t, .002, .12, .12); o.start(t); o.stop(t + .2);
}
function pop() {
  if (!on) return; const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.setValueAtTime(380, t); o.frequency.exponentialRampToValueAtTime(820, t + .06);
  o.connect(g).connect(sfxBus); env(g, t, .002, .14, .1); o.start(t); o.stop(t + .15);
}
function tick() {
  if (!on) return; const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.value = 1500; o.connect(g).connect(sfxBus); env(g, t, .001, .03, .04); o.start(t); o.stop(t + .06);
}
function boing() {
  if (!on) return; const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'sine'; o.frequency.setValueAtTime(220, t); o.frequency.exponentialRampToValueAtTime(660, t + .12); o.frequency.exponentialRampToValueAtTime(440, t + .2);
  o.connect(g).connect(sfxBus); env(g, t, .005, .07, .22); o.start(t); o.stop(t + .3);
}
function land() {
  if (!on) return; const t = ctx.currentTime;
  const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(38, t + .35);
  o.connect(g).connect(sfxBus); env(g, t, .004, .5, .5); o.start(t); o.stop(t + .6);
  const n = ctx.createBufferSource(), ng = ctx.createGain(), f = ctx.createBiquadFilter(); n.buffer = noiseBuffer(1); f.type = 'lowpass'; f.frequency.value = 900;
  n.connect(f).connect(ng).connect(sfxBus); env(ng, t, .003, .35, .35); n.start(t); n.stop(t + .5);
  setTimeout(() => chime(84), 140);
}
function swish() {
  if (!on) return; const t = ctx.currentTime, n = ctx.createBufferSource(), g = ctx.createGain(), f = ctx.createBiquadFilter();
  n.buffer = noiseBuffer(1); f.type = 'bandpass'; f.Q.value = 2; f.frequency.setValueAtTime(300, t); f.frequency.exponentialRampToValueAtTime(2400, t + .35);
  n.connect(f).connect(g).connect(sfxBus); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.25, t + .15); g.gain.linearRampToValueAtTime(0, t + .45); n.start(t); n.stop(t + .5);
}

/* ---------------- per-frame mix ---------------- */
function update(s) {
  Object.assign(state, s); if (!on || !ctx) return;
  const t = ctx.currentTime;
  windGain.gain.setTargetAtTime(.05 + Math.min(.25, (state.wind - 1) * .14), t, .3);
  windFilter.frequency.setTargetAtTime(380 + state.wind * 180, t, .4);
  whooshGain.gain.setTargetAtTime(Math.min(.55, state.spin * .18), t, .06);
  whooshFilter.frequency.setTargetAtTime(400 + Math.min(3000, state.spin * 700), t, .06);
  beeGain.gain.setTargetAtTime(Math.min(.05, state.bee * .05), t, .2);
  if (beeOsc) beeOsc.frequency.setTargetAtTime(190 + Math.sin(t * 3) * 12, t, .1);
  cricketGain.gain.setTargetAtTime(state.night, t, .5);
}
function setOn(v) {
  if (v && !ctx) init();
  on = v; if (!ctx) return;
  if (v) { ctx.resume(); nextBar = Math.max(nextBar, ctx.currentTime + .1); }
  master.gain.setTargetAtTime(v ? .9 : 0, ctx.currentTime, .25);
  if (!v) setTimeout(() => { if (!on) ctx.suspend(); }, 900);
}
export const sfx = {setOn, isOn: () => on, update, chime, tink, pop, tick, boing, land, swish};
