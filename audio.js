// Vael soundscape: everything is synthesised live with Web Audio, no sound files.
// Starts silent; the browser only allows audio after a click, so it's switched on from the Sound button.

let ctx = null, master, musicBus, sfxBus, ambBus, reverb, denFilter, on = false, inDen = false;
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
  musicBus = ctx.createGain(); musicBus.gain.value = .38;
  denFilter = ctx.createBiquadFilter(); denFilter.type = 'lowpass'; denFilter.frequency.value = 20000;
  musicBus.connect(denFilter); denFilter.connect(master); denFilter.connect(reverb);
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
  const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 520; lp.Q.value = .7;
  [196, 201].forEach(f => { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.connect(lp); o.start(); if (!beeOsc) beeOsc = o; });
  const trem = ctx.createOscillator(), tremG = ctx.createGain(); trem.frequency.value = 19; tremG.gain.value = .004; trem.connect(tremG).connect(beeGain.gain); trem.start();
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
function tone(t, f0, f1, dur, vol, pan, type = 'sine') {
  const o = ctx.createOscillator(), g = ctx.createGain(), p = ctx.createStereoPanner(); o.type = type; p.pan.value = pan;
  o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + Math.min(.02, dur / 4)); g.gain.linearRampToValueAtTime(0, t + dur);
  o.connect(g).connect(p).connect(ambBus); o.start(t); o.stop(t + dur + .02);
}
const BIRDS = [
  (t, f, p) => chirp(t, f),                                                                     // little warble
  (t, f, p) => { const n = 6 + Math.floor(rand(0, 8)); for (let i = 0; i < n; i++) tone(t + i * .045, f * 1.1, f * (i % 2 ? .95 : 1.2), .035, .04, p); },   // trill
  (t, f, p) => { tone(t, f * .7, f * .75, .28, .05, p); tone(t + .38, f * .9, f * .62, .32, .05, p); },                                              // two-note whistle
  (t, f, p) => { for (let i = 0; i < 3; i++) tone(t + i * .22, f * (1.25 - i * .12), f * (1.05 - i * .12), .14, .045, p); },                       // falling three
  (t, f, p) => { tone(t, f * .5, f * .9, .18, .05, p); tone(t + .2, f * .9, f * .55, .2, .04, p); }                                               // swoop up-down
];
let nextBird = 0, nextCricket = 0;
function scheduleCritters() {
  setInterval(() => {
    if (!on) return; const now = ctx.currentTime;
    if (now > nextBird) {
      if (Math.random() < 1 - state.night) { const t = now + .05, f = rand(1900, 3600), p = rand(-.85, .85); BIRDS[Math.floor(rand(0, BIRDS.length))](t, f, p);
        if (Math.random() < .35) BIRDS[Math.floor(rand(0, BIRDS.length))](t + rand(.6, 1.4), f * rand(.8, 1.2), -p); }   // a second bird answers
      nextBird = now + rand(2.2, 7.5);
    }
    if (state.night > .2 && now > nextCricket) { for (let i = 0; i < 4; i++) if (Math.random() < state.night * .7) cricket(now + rand(0, 1.2)); nextCricket = now + rand(.8, 2.4); }
  }, 300);
}

/* ---------------- music: a little music box over soft pads ---------------- */
const NOTE = n => 440 * Math.pow(2, (n - 69) / 12);
const C = [60, 64, 67], Am = [57, 60, 64], F = [53, 57, 60], G = [55, 59, 62], Em = [52, 55, 59], Dm = [50, 53, 57];
const DAY = [[C, Am, F, G], [F, G, Em, Am], [C, G, Am, F], [Am, F, C, G], [Dm, G, C, Am], [F, C, Dm, G]];
const NIGHT = [[Am, Em, F, Em], [F, Am, Em, Am], [Dm, Am, F, Em]];
const PENTA = [0, 2, 4, 7, 9, 12, 14, 16];

// instruments
function inst(kind, t, midi, vel, dest = musicBus, len = .5) {
  const f = NOTE(midi), g = ctx.createGain(), out = g; g.connect(dest);
  const osc = (type, fr, gain, dec, det = 0) => { const o = ctx.createOscillator(), gg = ctx.createGain(); o.type = type; o.frequency.value = fr; o.detune.value = det; gg.gain.value = gain; o.connect(gg).connect(out); o.start(t); o.stop(t + dec + .1); return o; };
  if (kind === 'box') { osc('sine', f, 1, 1.8); osc('sine', f * 3.01, .22, 1); env(g, t, .004, vel, 1.6); }
  else if (kind === 'marimba') { osc('sine', f, 1, .7); osc('sine', f * 4, .12, .15); osc('triangle', f * 2, .1, .3); env(g, t, .003, vel * 1.1, .55); }
  else if (kind === 'bell') { osc('sine', f, 1, 2.6); osc('sine', f * 2.76, .3, 1.2); osc('sine', f * 5.4, .08, .5); env(g, t, .002, vel * .8, 2.4); }
  else if (kind === 'flute') {
    const o = osc('sine', f, 1, len + .4), v = ctx.createOscillator(), vg = ctx.createGain(); v.frequency.value = 5.2; vg.gain.value = f * .006; v.connect(vg).connect(o.frequency); v.start(t); v.stop(t + len + .5);
    osc('sine', f * 2, .08, len + .4);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vel * .7, t + .08); g.gain.setValueAtTime(vel * .6, t + len); g.gain.linearRampToValueAtTime(0, t + len + .35);
  }
}
const pluck = (t, midi, vel = .18, dest = musicBus) => inst('box', t, midi, vel, dest);
function pad(t, chord, len) {
  const g = ctx.createGain(), lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 650 - state.night * 280;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.03, t + 1.4); g.gain.linearRampToValueAtTime(0, t + len + .8);
  lp.connect(g).connect(musicBus);
  chord.forEach(n => [-7, 7].forEach(d => { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = NOTE(n - 12); o.detune.value = d; o.connect(lp); o.start(t); o.stop(t + len + .9); }));
}
// a motif is a rhythm + a contour; it's reused across a phrase and varied each time
const makeMotif = () => {
  const slots = []; for (let i = 0; i < 8; i++) if (Math.random() < (i % 2 ? .3 : .62)) slots.push(i);
  if (!slots.length) slots.push(0);
  let deg = Math.floor(rand(2, 5)); const notes = slots.map(() => (deg = Math.max(0, Math.min(7, deg + Math.floor(rand(-2, 3))))));
  return {slots, notes};
};
let nextBar = 0, phrase = 0, barInPhrase = 0, prog = DAY[0], motif = null, lead = 'box', rest = false;
const LEADS = ['box', 'marimba', 'flute', 'bell'];
function newPhrase() {
  phrase++; barInPhrase = 0;
  const pool = state.night > .5 ? NIGHT : DAY; prog = pool[Math.floor(rand(0, pool.length))];
  rest = phrase % 5 === 0 || Math.random() < .12;                 // breathing room: pads and the odd bell only
  if (phrase % 2 === 1 || !motif) motif = makeMotif();
  if (phrase % 2 === 1) lead = state.night > .5 ? (Math.random() < .5 ? 'bell' : 'flute') : LEADS[Math.floor(rand(0, LEADS.length))];
}
function startMusic() {
  nextBar = ctx.currentTime + .3; newPhrase();
  setInterval(() => {
    if (!on) return;
    while (nextBar < ctx.currentTime + 1.5) {
      const beat = 60 / (86 - state.night * 22), len = beat * 4, chord = prog[barInPhrase];
      pad(nextBar, chord, len);
      if (!rest || barInPhrase === 0) inst(state.night > .5 ? 'bell' : 'marimba', nextBar, chord[0] - 12, .1);
      if (!rest && Math.random() < .5) inst('marimba', nextBar + beat * 2, chord[2] - 12, .06);
      if (rest) { if (Math.random() < .5) inst('bell', nextBar + beat * Math.floor(rand(0, 3)), chord[Math.floor(rand(0, 3))] + 12, .05); }
      else {
        const shift = chord[0] - 60, vary = barInPhrase % 2 === 1;
        motif.slots.forEach((s, i) => {
          if (vary && Math.random() < .3) return;                       // drop some notes on the answer bars
          let deg = motif.notes[i] + (vary ? Math.floor(rand(-1, 2)) : 0); deg = Math.max(0, Math.min(7, deg));
          let m = 72 + PENTA[deg] + (shift < -4 ? -12 : 0) + (shift % 12 === 0 ? 0 : 0);
          // keep the note friendly with the chord: snap to the nearest chord tone on strong beats
          if (s % 4 === 0) { const ct = chord.map(c => c + 12 * Math.round((m - c) / 12)); m = ct.reduce((a, b) => Math.abs(b - m) < Math.abs(a - m) ? b : a); }
          inst(lead, nextBar + s * beat / 2 + rand(0, .01), m, (lead === 'flute' ? .09 : .11) * (state.night > .5 ? .7 : 1), musicBus, beat * .9);
        });
        if (barInPhrase === 3 && Math.random() < .5) inst('bell', nextBar + beat * 3.5, chord[0] + 24, .04);   // little sparkle to end a phrase
      }
      nextBar += len; if (++barInPhrase > 3) newPhrase();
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

// a cute little toot: short, higher pitch, a soft flutter and a tiny upward squeak at the end
function fart() {
  if (!on) return; const t = ctx.currentTime, dur = .16 + Math.random() * .14, base = 300 + Math.random() * 110;
  const o = ctx.createOscillator(), g = ctx.createGain(), lp = ctx.createBiquadFilter(), flut = ctx.createOscillator(), fg = ctx.createGain();
  o.type = 'triangle'; o.frequency.setValueAtTime(base * .9, t); o.frequency.linearRampToValueAtTime(base * 1.08, t + dur * .35); o.frequency.exponentialRampToValueAtTime(base * .78, t + dur * .8); o.frequency.exponentialRampToValueAtTime(base * 1.3, t + dur);
  flut.type = 'sine'; flut.frequency.value = 38 + Math.random() * 10; fg.gain.value = .22; flut.connect(fg).connect(g.gain);
  lp.type = 'lowpass'; lp.frequency.value = 1800; lp.Q.value = 2;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.42, t + .015); g.gain.setValueAtTime(.42, t + dur * .75); g.gain.linearRampToValueAtTime(0, t + dur);
  o.connect(lp).connect(g).connect(sfxBus); o.start(t); o.stop(t + dur + .03); flut.start(t); flut.stop(t + dur + .03);
  const n = ctx.createBufferSource(), ng = ctx.createGain(), f = ctx.createBiquadFilter(); n.buffer = noiseBuffer(1); f.type = 'bandpass'; f.frequency.value = 900; f.Q.value = 1.5;
  n.connect(f).connect(ng).connect(sfxBus); env(ng, t, .01, dur * .6, .06); n.start(t); n.stop(t + dur + .05);
}

// moose sneeze: a rising "ah... ah..." then a burst of noise
function sneeze() {
  if (!on) return; const t = ctx.currentTime + .01;
  syllable(t, 300, .22, .8); syllable(t + .32, 360, .26, .9);
  const n = ctx.createBufferSource(), ng = ctx.createGain(), f = ctx.createBiquadFilter(); n.buffer = noiseBuffer(1); f.type = 'bandpass'; f.frequency.setValueAtTime(2600, t + .66); f.frequency.exponentialRampToValueAtTime(700, t + .95); f.Q.value = .8;
  n.connect(f).connect(ng).connect(sfxBus); env(ng, t + .66, .01, .22, .6); n.start(t + .66); n.stop(t + 1.1);
  syllable(t + .68, 230, .16, 1);
}
// gnome trips over: a low little "oof" and a soft thud
function oof() { if (!on) return; const t = ctx.currentTime + .01; syllable(t, 250, .14, .8); land(); }
// party: a quick bouncy arpeggio run
function party() { if (!on) return; const t = ctx.currentTime; [72, 76, 79, 84, 79, 76, 81, 84, 88].forEach((m, i) => pluck(t + i * .11, m, .18, sfxBus)); }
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
  n.connect(f).connect(g).connect(sfxBus); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.05, t + .15); g.gain.linearRampToValueAtTime(0, t + .45); n.start(t); n.stop(t + .5);
}

// little gnome voices: a buzzy source through two vowel formants, one to three syllables
const VOWELS = [[270, 2290], [300, 870], [730, 1090], [570, 840], [440, 1020], [400, 2000]];
function syllable(t, pitch, dur, vol) {
  const src = ctx.createOscillator(), g = ctx.createGain(); src.type = 'sawtooth';
  const v = VOWELS[Math.floor(rand(0, VOWELS.length))], v2 = VOWELS[Math.floor(rand(0, VOWELS.length))];
  src.frequency.setValueAtTime(pitch, t); src.frequency.linearRampToValueAtTime(pitch * rand(.85, 1.35), t + dur);
  const out = ctx.createGain(); out.gain.value = 1;
  [0, 1].forEach(k => { const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 9; f.frequency.setValueAtTime(v[k], t); f.frequency.linearRampToValueAtTime(v2[k], t + dur); src.connect(f).connect(out); });
  out.connect(g).connect(sfxBus);
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + .02); g.gain.setValueAtTime(vol, t + dur * .7); g.gain.linearRampToValueAtTime(0, t + dur);
  src.start(t); src.stop(t + dur + .02);
}
function voice() {
  if (!on) return; const t = ctx.currentTime + .01, n = 1 + Math.floor(rand(0, 3)), base = rand(380, 560);
  let s = t; for (let i = 0; i < n; i++) { const d = rand(.09, .2); syllable(s, base * (1 + i * rand(-.1, .25)), d, .9); s += d + rand(.01, .05); }
}
function quack() {
  if (!on) return; const t = ctx.currentTime + .01;
  for (let i = 0; i < (Math.random() < .5 ? 1 : 2); i++) {
    const s = t + i * .2, o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    o.type = 'sawtooth'; o.frequency.setValueAtTime(260, s); o.frequency.linearRampToValueAtTime(180, s + .14);
    f.type = 'bandpass'; f.frequency.value = 1100; f.Q.value = 3; o.connect(f).connect(g).connect(ambBus);
    g.gain.setValueAtTime(0, s); g.gain.linearRampToValueAtTime(.12, s + .015); g.gain.linearRampToValueAtTime(0, s + .15); o.start(s); o.stop(s + .17);
  }
}

// inside the den: music sounds like it's coming through the wall, the fire crackles
function crackle() {
  if (!on || !inDen) return; const t = ctx.currentTime, n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = noiseBuffer(.2); f.type = 'highpass'; f.frequency.value = rand(1500, 4000);
  n.connect(f).connect(g).connect(sfxBus); g.gain.setValueAtTime(rand(.04, .12), t); g.gain.exponentialRampToValueAtTime(.0001, t + rand(.03, .09)); n.start(t); n.stop(t + .12);
}
setInterval(() => { if (on && inDen) for (let i = 0; i < 3; i++) if (Math.random() < .5) setTimeout(crackle, Math.random() * 300); }, 320);
function setDen(v) {
  inDen = v; if (!ctx) return; const t = ctx.currentTime;
  denFilter.frequency.setTargetAtTime(v ? 700 : 20000, t, .4);
  ambBus.gain.setTargetAtTime(v ? .15 : .7, t, .4);
}

/* ---------------- per-frame mix ---------------- */
function update(s) {
  Object.assign(state, s); if (!on || !ctx) return;
  const t = ctx.currentTime;
  windGain.gain.setTargetAtTime(.05 + Math.min(.25, (state.wind - 1) * .14), t, .3);
  windFilter.frequency.setTargetAtTime(380 + state.wind * 180, t, .4);
  whooshGain.gain.setTargetAtTime(Math.min(.1, state.spin * .03), t, .08);
  whooshFilter.frequency.setTargetAtTime(400 + Math.min(3000, state.spin * 700), t, .06);
  beeGain.gain.setTargetAtTime(Math.min(.008, state.bee * state.bee * .008), t, .35);
  if (beeOsc) beeOsc.frequency.setTargetAtTime(190 + Math.sin(t * 3) * 12, t, .1);
  cricketGain.gain.setTargetAtTime(state.night, t, .5);
}
function setOn(v) {
  if (v && !ctx) init();
  on = v; if (!ctx) return;
  if (v) { ctx.resume(); nextBar = Math.max(nextBar, ctx.currentTime + .1); }
  master.gain.setTargetAtTime(v ? .225 : 0, ctx.currentTime, .25);
  if (!v) setTimeout(() => { if (!on) ctx.suspend(); }, 900);
}

function plop(big = 0) {
  if (!on) return; const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'sine'; o.frequency.setValueAtTime(big ? 300 : 520, t); o.frequency.exponentialRampToValueAtTime(big ? 90 : 180, t + .12);
  o.connect(g).connect(sfxBus); env(g, t, .002, big ? .3 : .12, .14); o.start(t); o.stop(t + .2);
  if (big) { const n = ctx.createBufferSource(), ng = ctx.createGain(), f = ctx.createBiquadFilter(); n.buffer = noiseBuffer(1); f.type = 'bandpass'; f.frequency.value = 1400; f.Q.value = .7;
    n.connect(f).connect(ng).connect(sfxBus); env(ng, t, .004, .22, .35); n.start(t); n.stop(t + .5); }
}
function reel() { if (!on) return; const t = ctx.currentTime; for (let i = 0; i < 5; i++) { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'square'; o.frequency.value = 2200 + i * 40;
  o.connect(g).connect(sfxBus); env(g, t + i * .035, .001, .02, .02); o.start(t + i * .035); o.stop(t + i * .035 + .03); } }
function whiff() { if (!on) return; const t = ctx.currentTime, n = ctx.createBufferSource(), ng = ctx.createGain(), f = ctx.createBiquadFilter(); n.buffer = noiseBuffer(1);
  f.type = 'bandpass'; f.frequency.setValueAtTime(600, t); f.frequency.exponentialRampToValueAtTime(3000, t + .25); n.connect(f).connect(ng).connect(sfxBus); env(ng, t, .01, .12, .25); n.start(t); n.stop(t + .4); }
export const sfx = {sneeze, oof, party, fart, plop, reel, whiff, setOn, isOn: () => on, update, chime, tink, pop, tick, boing, land, swish, voice, quack, setDen};
