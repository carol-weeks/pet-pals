/* Sound effects made with the Web Audio API, so the app needs no sound files and works offline.
 * Sounds.play("good") plays an action sound. Each day also has its own "sound of the day".
 * Copyright (C) 2026 carol. GNU AGPL v3 or later.
 */
"use strict";
window.Sounds = (() => {
  let ctx = null;
  let enabled = true;
  let volume = 0.8;

  function context() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  // One note: frequency (Hz), start (seconds from now), length, wave shape, loudness.
  function tone(freq, start, dur, type = "sine", vol = 0.18, slideTo = null) {
    const c = context();
    if (!c) return;
    const t = c.currentTime + start;
    const o = c.createOscillator();
    const g = c.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, vol * volume), t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(c.destination);
    o.start(t);
    o.stop(t + dur + 0.05);
  }

  // Soft filtered noise, for waves, rain and wind.
  function noise(start, dur, filterFreq, vol = 0.15, swell = true) {
    const c = context();
    if (!c) return;
    const t = c.currentTime + start;
    const len = Math.floor(c.sampleRate * dur);
    const buf = c.createBuffer(1, len, c.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    const src = c.createBufferSource();
    src.buffer = buf;
    const f = c.createBiquadFilter();
    f.type = "lowpass";
    f.frequency.value = filterFreq;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol * volume, t + (swell ? dur * 0.45 : 0.01));
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(c.destination);
    src.start(t);
    src.stop(t + dur);
  }

  const seq = (notes, type, vol) => notes.forEach(([f, s, d]) => tone(f, s, d, type, vol));

  const EFFECTS = {
    tap: () => tone(660, 0, 0.07, "triangle", 0.07),
    good: () => seq([[523, 0, 0.12], [659, 0.1, 0.12], [784, 0.2, 0.22]], "triangle", 0.16),
    bad: () => seq([[330, 0, 0.18], [247, 0.16, 0.32]], "sawtooth", 0.07),
    coin: () => seq([[988, 0, 0.08], [1319, 0.07, 0.28]], "square", 0.06),
    levelup: () => seq([[523, 0, 0.12], [659, 0.12, 0.12], [784, 0.24, 0.12], [1047, 0.36, 0.4]], "triangle", 0.17),
    streak: () => seq([[784, 0, 0.14], [988, 0.14, 0.14], [1175, 0.28, 0.14], [1568, 0.42, 0.5]], "sine", 0.16),
    sleep: () => seq([[523, 0, 0.3], [392, 0.3, 0.3], [330, 0.6, 0.6]], "sine", 0.12),
    alarm: () => seq([[880, 0, 0.1], [880, 0.22, 0.1], [880, 0.44, 0.1], [1175, 0.66, 0.35]], "square", 0.05),
    message: () => seq([[1047, 0, 0.08], [1568, 0.09, 0.16]], "sine", 0.12),
    open: () => tone(587, 0, 0.12, "sine", 0.08),
    cash: () => { noise(0, 0.12, 4000, 0.08, false); seq([[1319, 0.08, 0.1], [1760, 0.16, 0.3]], "triangle", 0.1); },
  };

  // A different sound for each day of the week.
  const DAILY = [
    ["Sunday Bells", () => seq([[784, 0, 0.6], [659, 0.4, 0.6], [523, 0.8, 0.6], [392, 1.2, 1.0]], "sine", 0.16)],
    ["Morning Birdsong", () => {
      for (let i = 0; i < 6; i++) tone(2200 + (i % 3) * 300, i * 0.18, 0.12, "sine", 0.1, 3200 + (i % 2) * 400);
      tone(1800, 1.2, 0.25, "sine", 0.1, 2600);
    }],
    ["Ocean Waves", () => { noise(0, 1.6, 700, 0.18); noise(1.2, 1.6, 900, 0.14); }],
    ["Gentle Rain", () => {
      noise(0, 2.0, 2500, 0.06);
      for (let i = 0; i < 10; i++) tone(1500 + Math.random() * 1500, Math.random() * 1.8, 0.05, "sine", 0.06);
    }],
    ["Wind Chimes", () => [1047, 1319, 1568, 1760, 2093, 1568, 1319].forEach((f, i) =>
      tone(f, i * 0.16 + Math.random() * 0.05, 0.9, "sine", 0.08))],
    ["Heartbeat Pulse", () => [0, 0.8].forEach((s) => { tone(70, s, 0.14, "sine", 0.45); tone(60, s + 0.2, 0.16, "sine", 0.38); })],
    ["Happy Fanfare", () => seq([[523, 0, 0.15], [523, 0.15, 0.15], [523, 0.3, 0.15], [659, 0.45, 0.4], [784, 0.85, 0.5]], "triangle", 0.15)],
  ];

  function dayIndex() {
    return new Date().getDay(); // 0 = Sunday
  }

  return {
    play(name) {
      if (!enabled || !EFFECTS[name]) return;
      try { EFFECTS[name](); } catch (e) { /* no audio on this device */ }
    },
    playDaily() {
      if (!enabled) return;
      try { DAILY[dayIndex()][1](); } catch (e) { /* no audio */ }
    },
    dailyName() { return DAILY[dayIndex()][0]; },
    setEnabled(v) { enabled = !!v; },
    isEnabled() { return enabled; },
    unlock() { try { context(); } catch (e) { /* ignore */ } },
  };
})();
