/* Pet Pals for phones and browsers. Same game as the desktop app (pet_pals.py).
 * Works with TalkBack (Android) and VoiceOver (iPhone): only real buttons, headings
 * and labels, every message is announced, and focus moves into and out of pop-ups.
 * Copyright (C) 2026 carol. GNU AGPL v3 or later.
 */
"use strict";

const D = window.PET_DATA;
const SAVE_KEY = "petpals-save-v1";
const TICK_MS = 60000;
const MAX_OFFLINE_TICKS = 120;
const STATS = D.STATS;
const STAT_LABEL = Object.fromEntries(STATS);
const SHOP_BY_NAME = Object.fromEntries(D.SHOP.map((s) => [s[0], s]));
const NATIVE = window.AppNative || null; // set by the Android and iPhone apps

const $ = (id) => document.getElementById(id);
const clamp = (v) => Math.max(0, Math.min(100, Math.round(v)));
const rand = (n) => Math.floor(Math.random() * n);
const pick = (a) => a[rand(a.length)];
const fmt = (s, o) => s.replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
function sample(a, n) {
  const c = a.slice();
  for (let i = c.length - 1; i > 0; i--) { const j = rand(i + 1); [c[i], c[j]] = [c[j], c[i]]; }
  return c.slice(0, n);
}
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
// Put a leading emoji in a span that screen readers skip, so TalkBack and VoiceOver
// say "Care" instead of "bathtub, Care". Sighted players still see the emoji.
function setLabel(elm, text) {
  const m = text.match(/^(\S+)\s+([\s\S]*)$/);
  elm.textContent = "";
  if (m && !/[A-Za-z0-9]/.test(m[1])) {
    const icon = el("span", "icon", m[1]);
    icon.setAttribute("aria-hidden", "true");
    elm.append(icon, " " + m[2]);
  } else elm.textContent = text;
}
function button(text, onClick, label) {
  const b = el("button");
  setLabel(b, text);
  b.type = "button";
  if (label) b.setAttribute("aria-label", label);
  b.addEventListener("click", onClick);
  return b;
}

function levelWord(v) {
  if (v >= 80) return "great";
  if (v >= 60) return "good";
  if (v >= 40) return "okay";
  if (v >= 20) return "low";
  return "very low";
}

function pronouns(pet) {
  let w;
  if (pet && pet.gender === "girl") w = { they: "she", them: "her", their: "her", are: "is" };
  else if (pet && pet.gender === "boy") w = { they: "he", them: "him", their: "his", are: "is" };
  else w = { they: "they", them: "them", their: "their", are: "are" };
  for (const [k, v] of Object.entries(w)) w[k[0].toUpperCase() + k.slice(1)] = v[0].toUpperCase() + v.slice(1);
  return w;
}
const verb = (pet, s, plain) => (pet && pet.gender ? s : plain); // "leans" / "lean"

function newPet(name, species, gender) {
  return {
    name, species, gender, born: Date.now() / 1000,
    fullness: 80, thirst: 80, happiness: 80, energy: 80, clean: 80, health: 100,
    xp: 0, level: 1, tricks: [], wearing: null, asleep: false,
  };
}

// Dates use the phone's local day. The quote matches the desktop app on the same day.
function dayParts(d = new Date()) { return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000; }
function todayStr(offset = 0) {
  const d = new Date(); d.setDate(d.getDate() + offset);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function quoteOfTheDay() {
  const ordinal = dayParts() + 719163; // same as Python's date.toordinal()
  const [t, who] = D.DAILY_QUOTES[ordinal % D.DAILY_QUOTES.length];
  return `“${t}”` + (who ? ` — ${who}` : "");
}

// ------------------------------------------------------------------ speech
const Speech = {
  available() { return !!NATIVE || "speechSynthesis" in window; },
  say(text) {
    const rate = Number(data.rate) || 1;
    if (NATIVE) { try { NATIVE.speak(text, rate); } catch (e) { /* ignore */ } return; }
    if (!("speechSynthesis" in window)) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = rate;
    speechSynthesis.speak(u);
  },
  stop() {
    if (NATIVE) { try { NATIVE.stop(); } catch (e) { /* ignore */ } return; }
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  },
};

function screenReaderOnNative() {
  try { return !!(NATIVE && NATIVE.isScreenReaderOn()); } catch (e) { return false; }
}

// ------------------------------------------------------------------ save and load
let data = load();

function load() {
  let d = {
    pets: [], active: 0, coins: 30, inventory: { "Yummy Treat": 2, "Squeaky Toy": 1 }, owned_wear: [],
    speech: null, large_text: false, contrast: false, rate: 1, unlocked: [],
    last_tick: Date.now() / 1000, trivia_best: 0, streak: 0, best_streak: 0, last_visit: null,
    sounds: true, daily_sound_day: null,
  };
  try { Object.assign(d, JSON.parse(localStorage.getItem(SAVE_KEY)) || {}); } catch (e) { /* new game */ }
  const ticks = Math.floor((Date.now() / 1000 - (d.last_tick || Date.now() / 1000)) / (TICK_MS / 1000));
  const n = Math.floor(Math.min(Math.max(ticks, 0), MAX_OFFLINE_TICKS) / 3);
  for (let i = 0; i < n; i++) d.pets.forEach(decay);
  d.last_tick = Date.now() / 1000;
  return d;
}

function save() {
  data.last_tick = Date.now() / 1000;
  try { localStorage.setItem(SAVE_KEY, JSON.stringify(data)); } catch (e) { /* storage full or blocked */ }
}

function pet() {
  if (!data.pets.length) return null;
  data.active = Math.min(data.active, data.pets.length - 1);
  return data.pets[data.active];
}

// ------------------------------------------------------------------ messages
let announceTimer = null;
function say(text, speak = true) {
  $("status").textContent = text;
  // Inside a pop-up, the rest of the page is hidden from screen readers, so use the pop-up's own region.
  const live = $("dlg").open ? $("dlg-live") : $("status");
  if (live.id === "dlg-live") live.textContent = text;
  const voiceOn = speak && data.speech;
  // In the phone apps with TalkBack or VoiceOver on, the app announces messages itself,
  // so the page's own live regions stay quiet (no double reading).
  const nativeSR = !!NATIVE && screenReaderOnNative();
  for (const id of ["status", "dlg-live"]) $(id).setAttribute("aria-live", nativeSR ? "off" : "polite");
  if (nativeSR && !voiceOn) {
    try { NATIVE.announce(text); } catch (e) { /* ignore */ }
  } else {
    // Clear and refill so the same message is announced again.
    clearTimeout(announceTimer);
    live.textContent = "";
    announceTimer = setTimeout(() => { live.textContent = text; }, 80);
  }
  if (voiceOn) Speech.say(text);
}

// When TalkBack is on in the Android app, the app announces messages itself; keep live regions quiet.
function setupLiveRegions() {
  if (NATIVE && screenReaderOnNative()) {
    $("status").setAttribute("aria-live", "off");
    $("dlg-live").setAttribute("aria-live", "off");
  }
}

function needPet() {
  const p = pet();
  if (!p) {
    say("You do not have a pet yet. Go to the Pets section to adopt one.");
    showTab("pets");
    return false;
  }
  if (p.asleep) {
    say(`${p.name} is sleeping. Press Wake up on the Care page first.`);
    return false;
  }
  return true;
}

function change(effects, xp = 0) {
  const p = pet();
  for (const [k, v] of Object.entries(effects)) p[k] = clamp(p[k] + v);
  if (xp) addXp(xp);
  refresh();
  save();
}

function addXp(amount) {
  const p = pet();
  p.xp += amount;
  while (p.xp >= p.level * 50) {
    p.xp -= p.level * 50;
    p.level += 1;
    data.coins += 10;
    const lv = p.level, n = p.name;
    setTimeout(() => Sounds.play("levelup"), 2400);
    setTimeout(() => say(`Level up! ${n} is now level ${lv}. You earned 10 bonus coins.`), 2500);
  }
}

function ageText(p) {
  const days = Math.floor((Date.now() / 1000 - p.born) / 86400);
  return days === 0 ? "born today" : `${plural(days, "day")} old`;
}

function mood(p) {
  if (p.asleep) return "sleeping peacefully 💤";
  if (p.health < 30) return "feeling sick 🤒";
  const low = STATS.filter(([k]) => p[k] < 25).map(([, l]) => l.toLowerCase());
  if (low.length) return "in need of help with " + low.join(", ");
  const avg = STATS.reduce((s, [k]) => s + p[k], 0) / STATS.length;
  if (avg >= 80) return "super happy 😄";
  if (avg >= 60) return "happy 🙂";
  return "doing okay 😐";
}

function summary() {
  const p = pet();
  if (!p) return "You have no pet yet. Open the Pets section to adopt one.";
  const g = p.gender ? `a ${p.gender} ` : "";
  const parts = [`${p.name}, ${g}${p.species}, level ${p.level}, ${ageText(p)}, is ${mood(p)}.`];
  for (const [k, l] of STATS) parts.push(`${l} ${p[k]} percent, ${levelWord(p[k])}.`);
  if (p.wearing) parts.push(`Wearing a ${p.wearing}.`);
  const others = data.pets.filter((o) => o !== p && !o.asleep && STATS.some(([k]) => o[k] < 25)).map((o) => o.name);
  if (others.length) parts.push(`Your other pets needing help: ${others.join(", ")}.`);
  parts.push(`You have ${data.coins} coins.`);
  return parts.join(" ");
}

// ------------------------------------------------------------------ pop-up dialogs
const dlg = $("dlg");
let dlgCancel = null;
let dlgToken = 0;
let numberHandler = null;

function openDialog(title, onCancel) {
  dlgToken++;
  dlgCancel = onCancel || null;
  numberHandler = null;
  $("dlg-title").textContent = title;
  $("dlg-body").innerHTML = "";
  $("dlg-live").textContent = "";
  if (!dlg.open) dlg.showModal();
  return $("dlg-body");
}
function closeDialog() {
  dlgCancel = null;
  numberHandler = null;
  if (dlg.open) dlg.close();
}
function cancelDialog() {
  const cb = dlgCancel;
  closeDialog();
  if (cb) cb();
}
dlg.addEventListener("cancel", (e) => { e.preventDefault(); cancelDialog(); });
$("dlg-close").addEventListener("click", cancelDialog);
dlg.addEventListener("keydown", (e) => {
  if (!numberHandler || e.target.tagName === "INPUT") return;
  if (/^[1-9]$/.test(e.key)) { e.preventDefault(); numberHandler(Number(e.key) - 1); }
});
// After the pop-up opens, put screen reader focus on its first useful button.
function focusLater(elm) { setTimeout(() => { if (elm && dlg.open) elm.focus(); }, 60); }

function choose(title, prompt, options) {
  return new Promise((resolve) => {
    const body = openDialog(title, () => resolve(null));
    body.append(el("p", "question", prompt));
    const list = el("div", "choices");
    options.forEach((o, i) => list.append(button(o, () => { closeDialog(); resolve(i); })));
    body.append(list);
    focusLater(list.firstChild);
    say(prompt);
  });
}

function askText(title, prompt, dflt = "") {
  return new Promise((resolve) => {
    const body = openDialog(title, () => resolve(null));
    const form = el("form");
    const id = "ask-" + dlgToken;
    const lab = el("label", "question", prompt);
    lab.htmlFor = id;
    const row = el("div", "entry-row");
    const input = el("input");
    input.id = id; input.value = dflt; input.autocomplete = "off"; input.maxLength = 30;
    const ok = el("button", "", "OK"); ok.type = "submit";
    row.append(input, ok);
    form.append(lab, row);
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const t = input.value.trim();
      if (!t) { say("Please type a name first."); input.focus(); return; }
      closeDialog(); resolve(t);
    });
    body.append(form);
    focusLater(input);
    say(prompt);
  });
}

function alertBox(title, text) {
  const body = openDialog(title);
  body.append(el("p", "", text));
  focusLater($("dlg-close"));
  say(text);
}

// ------------------------------------------------------------------ sections
function showTab(name, focusHeading = true) {
  document.querySelectorAll("main > section").forEach((s) => { s.hidden = s.id !== name; });
  document.querySelectorAll("#tabs button").forEach((b) => {
    if (b.dataset.tab === name) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  if (focusHeading) {
    const h = document.querySelector(`#${name} h2`);
    window.scrollTo(0, 0);
    if (h) h.focus();
  }
}
function currentTab() {
  const s = document.querySelector("main > section:not([hidden])");
  return s ? s.id : "home";
}

// ------------------------------------------------------------------ refresh screen
function refresh() {
  const p = pet();
  const bars = $("bars");
  bars.innerHTML = "";
  if (!p) {
    $("pet-title").textContent = "No pet yet";
    $("face").textContent = "🏠";
    $("face").setAttribute("aria-label", "An empty pet house");
    $("mood").textContent = "Open the Pets section and adopt a pet!";
  } else {
    const sp = D.SPECIES[p.species];
    const wear = p.wearing ? ` wearing a ${p.wearing}` : "";
    const sym = { girl: " ♀", boy: " ♂" }[p.gender] || "";
    $("pet-title").textContent = `${p.name}${sym} the ${p.species}${wear} · Level ${p.level}`;
    $("face").textContent = sp.emoji + (p.asleep ? "💤" : "");
    $("face").setAttribute("aria-label", `Picture of ${p.name}, ${p.gender || ""} ${p.species}${wear}, ${mood(p)}`);
    $("mood").textContent = `${p.name} is ${mood(p)} · ${ageText(p)} · XP ${p.xp} of ${p.level * 50}`;
    for (const [k, l] of STATS) {
      const row = el("div", "bar-row");
      const name = el("span", "", l);
      name.setAttribute("aria-hidden", "true");
      const bar = el("div", "bar" + (p[k] < 25 ? " low" : ""));
      bar.setAttribute("role", "progressbar");
      bar.setAttribute("aria-label", l);
      bar.setAttribute("aria-valuemin", "0");
      bar.setAttribute("aria-valuemax", "100");
      bar.setAttribute("aria-valuenow", String(p[k]));
      bar.setAttribute("aria-valuetext", `${p[k]} percent, ${levelWord(p[k])}`);
      const fill = el("span"); fill.style.width = p[k] + "%";
      bar.append(fill);
      const val = el("span", "", p[k] + "%");
      val.setAttribute("aria-hidden", "true");
      row.append(name, bar, val);
      bars.append(row);
    }
  }
  const n = data.pets.length;
  $("coins").textContent = `🪙 Coins: ${data.coins}` + (n > 1 ? ` · 🐾 You have ${n} pets` : "");
  $("shop-coins").textContent = `You have ${data.coins} coins.`;
  $("streak").textContent = streakText();
  $("quote").textContent = quoteOfTheDay();
  setLabel($("sleep-btn"), p && p.asleep ? "☀️ Wake up" : "💤 Nap time");
  fillPetList();
}

function fillPetList() {
  const ul = $("pet-list");
  ul.innerHTML = "";
  if (!data.pets.length) ul.append(el("li", "", "No pets yet. Adopt one below!"));
  data.pets.forEach((p, i) => {
    const li = el("li");
    const playing = i === data.active;
    const text = `${D.SPECIES[p.species].emoji} ${p.name}, ${p.gender || ""} ${p.species}, level ${p.level}` +
      (playing ? " (playing now)" : "");
    const b = button(text, () => {
      data.active = i; refresh(); save();
      say(`You are now playing with ${p.name}.`);
    });
    if (playing) b.setAttribute("aria-current", "true");
    li.append(b);
    ul.append(li);
  });
}

function streakText() {
  return `🔥 Daily streak: ${plural(data.streak, "day")} · Best: ${data.best_streak}`;
}

// ------------------------------------------------------------------ time passing
function decay(p) {
  if (p.asleep) {
    p.energy = clamp(p.energy + 12);
    p.fullness = clamp(p.fullness - 1);
    p.thirst = clamp(p.thirst - 1);
    if (p.energy >= 100) p.asleep = false;
    return;
  }
  p.fullness = clamp(p.fullness - 3);
  p.thirst = clamp(p.thirst - 4);
  p.happiness = clamp(p.happiness - 2);
  p.energy = clamp(p.energy - 2);
  p.clean = clamp(p.clean - 2);
  const low = ["fullness", "thirst", "clean", "happiness"].filter((k) => p[k] < 20).length;
  p.health = clamp(p.health - 3 * low + (low === 0 ? 1 : 0));
}

function checkStreak() {
  const today = todayStr();
  if (data.last_visit === today) return null;
  const last = data.last_visit;
  data.streak = last === todayStr(-1) ? data.streak + 1 : 1;
  data.best_streak = Math.max(data.best_streak, data.streak);
  data.last_visit = today;
  const reward = 5 * Math.min(data.streak, 7);
  data.coins += reward;
  save();
  const start = last && data.streak === 1 ? "Your streak started over. " : "";
  return `${start}Daily streak: ${plural(data.streak, "day")} in a row! You get ${reward} bonus coins. Come back tomorrow for more.`;
}

function tick() {
  const msg = checkStreak();
  if (msg) say(`${msg} New animal quote: ${quoteOfTheDay()}`);
  const p = pet();
  const wasAsleep = p ? p.asleep : false;
  data.pets.forEach(decay);
  refresh();
  save();
  if (!p) return;
  if (wasAsleep && !p.asleep) { say(`${p.name} woke up full of energy!`); return; }
  const needs = STATS.filter(([k]) => p[k] < 20).map(([, l]) => l.toLowerCase());
  const others = data.pets.filter((o) => o !== p && !o.asleep && STATS.some(([k]) => o[k] < 20)).map((o) => o.name);
  if (needs.length) Sounds.play("message");
  if (needs.length) say(`${p.name} needs you! Low on: ${needs.join(", ")}.`);
  else if (others.length) say(`${others.join(", ")} need${others.length === 1 ? "s" : ""} you! Use Switch pet on the Home page.`);
}

// ------------------------------------------------------------------ care
const A = {}; // every button action, by name

A.status = () => say(summary());
A.dailySound = () => {
  if (!data.sounds) { say("Sound effects are off. Turn them on in Settings."); return; }
  Sounds.playDaily();
  say(`Today's sound is ${Sounds.dailyName()}.`);
};
// Browsers only allow sound after the first tap or key press. Then play today's sound once a day.
function firstTouch() {
  document.removeEventListener("pointerdown", firstTouch, true);
  document.removeEventListener("keydown", firstTouch, true);
  Sounds.unlock();
  if (data.sounds && data.daily_sound_day !== todayStr()) {
    data.daily_sound_day = todayStr();
    save();
    setTimeout(() => Sounds.playDaily(), 400);
  }
}
document.addEventListener("pointerdown", firstTouch, true);
document.addEventListener("keydown", firstTouch, true);
A.daily = () => say(`${streakText()}. Animal quote of the day: ${quoteOfTheDay()} Today's sound is ${Sounds.dailyName()}.`);

A.feed = async () => {
  if (!needPet()) return;
  const p = pet();
  const foods = [["Basic Kibble (free)", null]];
  for (const [item, count] of Object.entries(data.inventory)) {
    if (count > 0 && SHOP_BY_NAME[item] && SHOP_BY_NAME[item][1] === "food") foods.push([`${item} (you have ${count})`, item]);
  }
  const i = await choose(`Feed ${p.name}`, `What should ${p.name} eat?`, foods.map((f) => f[0]));
  if (i === null) return;
  if (p.fullness >= 95) { say(`${p.name} is too full to eat right now.`); return; }
  const item = foods[i][1];
  if (!item) { change({ fullness: 20 }, 2); say(`Crunch crunch. ${p.name} ate some kibble.`); return; }
  data.inventory[item] -= 1;
  change(SHOP_BY_NAME[item][3], 5);
  const fav = D.SPECIES[p.species].food;
  const extra = item === "Favorite Food" ? ` ${p.name} pretends it is ${fav}, ${pronouns(p).their} favorite!` : "";
  say(`Yum! ${p.name} loved the ${item}.${extra}`);
};

A.water = () => { if (!needPet()) return; change({ thirst: 40 }, 2); say(`Slurp slurp. ${pet().name} drank fresh water.`); };

A.bath = () => {
  if (!needPet()) return;
  const p = pet();
  if ((data.inventory["Bubble Shampoo"] || 0) > 0) {
    data.inventory["Bubble Shampoo"] -= 1;
    change({ clean: 60, happiness: 10 }, 4);
    say(`Bubbles everywhere! ${p.name} is sparkling clean and smells great.`);
    return;
  }
  const happy = ["Cat", "Hamster"].includes(p.species) ? -5 : 5;
  change({ clean: 40, happiness: happy }, 3);
  const note = happy < 0 ? ` ${pronouns(p).They} ${verb(p, "was", "were")} not a fan of the water.` : "";
  say(`Splash! ${p.name} is clean now.${note}`);
};

A.brush = () => {
  if (!needPet()) return;
  const p = pet();
  change({ clean: 15, happiness: 10 }, 2);
  say(`You gently brush ${p.name}. ${pronouns(p).They} ${verb(p, "leans", "lean")} into it happily.`);
};

A.sleep = () => {
  const p = pet();
  if (!p) { needPet(); return; }
  p.asleep = !p.asleep;
  Sounds.play(p.asleep ? "sleep" : "alarm");
  if (p.asleep) say(`Goodnight ${p.name}. Sweet dreams. Energy will come back while ${pronouns(p).they} ${verb(p, "sleeps", "sleep")}.`);
  else say(`${p.name} wakes up with a big stretch and a yawn.`);
  refresh(); save();
};

A.cleanHome = () => { if (!needPet()) return; change({ clean: 20, health: 5 }, 2); say(`You cleaned ${pet().name}'s home. Fresh and tidy!`); };

A.medicine = () => {
  if (!needPet()) return;
  if ((data.inventory.Medicine || 0) <= 0) { say("You have no medicine. You can buy some in the Pet Shop."); return; }
  data.inventory.Medicine -= 1;
  change({ health: 40 }, 3);
  say(`${pet().name} took ${pronouns(pet()).their} medicine and feels better.`);
};

A.vet = () => {
  if (!needPet()) return;
  if (data.coins < 15) { say("The vet costs 15 coins. Play games to earn more coins."); return; }
  data.coins -= 15;
  change({ health: 100, happiness: -5 }, 5);
  say(`The vet says ${pet().name} is healthy and strong! Health is full.`);
};

A.useItem = async () => {
  if (!needPet()) return;
  const p = pet();
  const items = Object.keys(data.inventory).filter((n) => data.inventory[n] > 0 && SHOP_BY_NAME[n] && ["food", "care"].includes(SHOP_BY_NAME[n][1]));
  if (!items.length) { say("You have no food or care items. Buy some in the Pet Shop."); return; }
  const i = await choose("Use an item", `What do you want to give ${p.name}?`, items.map((n) => `${n} (you have ${data.inventory[n]})`));
  if (i === null) return;
  const n = items[i];
  data.inventory[n] -= 1;
  const eff = SHOP_BY_NAME[n][3];
  change(eff, 4);
  say(`${p.name} enjoyed the ${n}! ` + Object.entries(eff).map(([k, v]) => `${STAT_LABEL[k]} ${v > 0 ? "up" : "down"}`).join(", ") + ".");
};

// ------------------------------------------------------------------ play
function tired(need = 15) {
  const p = pet();
  if (p.energy < need) { say(`${p.name} is too tired. Let ${pronouns(p).them} take a nap first.`); return true; }
  return false;
}

A.cuddle = () => { if (!needPet()) return; const p = pet(); change({ happiness: 15 }, 2); say(`You cuddle ${p.name}. ${D.SPECIES[p.species].sound}`); };

A.fetch = () => {
  if (!needPet() || tired()) return;
  const p = pet();
  const msg = ["Goldfish", "Turtle"].includes(p.species)
    ? `You float a little ball. ${p.name} nudges it back to you!`
    : pick([`You throw the ball far! ${p.name} races after it and brings it back.`,
      `${p.name} catches the ball in mid air! Amazing!`,
      `${p.name} runs off with the ball and wants you to chase ${pronouns(p).them}.`]);
  change({ happiness: 20, energy: -15, fullness: -5, thirst: -10 }, 6);
  say(msg);
};

A.walk = () => {
  if (!needPet() || tired(20)) return;
  const p = pet();
  const event = fmt(pick(D.WALK_EVENTS), { name: p.name });
  if (event.includes("coin")) data.coins += 3;
  change({ happiness: 20, energy: -20, health: 5, clean: -10, thirst: -10 }, 8);
  say(`You and ${p.name} go for a walk. ${event}`);
};

A.teach = () => {
  if (!needPet() || tired(10)) return;
  const p = pet();
  const left = D.SPECIES[p.species].tricks.filter((t) => !p.tricks.includes(t));
  if (!left.length) { say(`${p.name} already knows every trick! What a genius.`); return; }
  const trick = left[0];
  const chance = 0.35 + 0.05 * p.level + p.happiness / 400;
  if (Math.random() < chance) {
    p.tricks.push(trick);
    Sounds.play("good");
    change({ energy: -10, happiness: 10 }, 15);
    say(`Great job! ${p.name} learned to ${trick}!`);
  } else {
    change({ energy: -10 }, 4);
    say(`You practice ${trick} with ${p.name}. Almost! Try again.`);
  }
};

A.perform = () => {
  if (!needPet()) return;
  const p = pet();
  if (!p.tricks.length) { say(`${p.name} does not know any tricks yet. Use Teach a trick.`); return; }
  const t = pick(p.tricks);
  change({ happiness: 10, energy: -5 }, 3);
  say(`${p.name} does a perfect ${t}! Tricks known: ${p.tricks.join(", ")}.`);
};

A.talk = () => {
  if (!needPet()) return;
  const p = pet();
  change({ happiness: 5 }, 1);
  say(fmt(pick(D.TALK_REPLIES), Object.assign({ name: p.name, sound: D.SPECIES[p.species].sound }, pronouns(p))));
};

A.dance = () => {
  if (!needPet() || tired()) return;
  const p = pet();
  const moves = ["spins in a circle", `wiggles ${pronouns(p).their} tail`, "hops up and down", "sways side to side"];
  change({ happiness: 15, energy: -10, thirst: -5 }, 4);
  say(`Dance party! ${p.name} ${pick(moves)}. You are both grooving!`);
};

A.toy = async () => {
  if (!needPet()) return;
  const toys = Object.keys(data.inventory).filter((t) => data.inventory[t] > 0 && SHOP_BY_NAME[t] && SHOP_BY_NAME[t][1] === "toy");
  if (!toys.length) { say("You have no toys. Buy one in the Pet Shop."); return; }
  const i = await choose("Pick a toy", "Which toy?", toys);
  if (i === null) return;
  change(SHOP_BY_NAME[toys[i]][3], 4);
  say(`${pet().name} plays with the ${toys[i]} and has a blast!`);
};

A.dress = async () => {
  if (!needPet()) return;
  const p = pet();
  const owned = data.owned_wear;
  if (!owned.length) { say("You have no clothes yet. Buy some in the Pet Shop."); return; }
  const i = await choose("Dress up", `What should ${p.name} wear?`, owned.concat(["Take it off"]));
  if (i === null) return;
  if (i === owned.length) { p.wearing = null; say(`${p.name} is back to ${pronouns(p).their} natural look.`); }
  else { p.wearing = owned[i]; change({ happiness: 10 }, 2); say(`${p.name} looks adorable in the ${owned[i]}!`); }
  refresh(); save();
};

A.photo = () => {
  if (!needPet()) return;
  const p = pet();
  const look = p.wearing ? ` wearing a ${p.wearing}` : "";
  say(`Snap! A photo of ${p.name} the ${p.species}${look}. ${pronouns(p).They} ${verb(p, "looks", "look")} ${mood(p)}. ${D.SPECIES[p.species].about}`);
};

// ------------------------------------------------------------------ games
function gameDialog(title) {
  const body = openDialog(title, () => { refresh(); save(); say("Game closed."); });
  const q = el("p", "question");
  const area = el("div");
  const fb = el("p");
  body.append(q, area, fb);
  return { q, area, fb, token: dlgToken };
}
const stillOpen = (token) => dlg.open && token === dlgToken;
function later(token, ms, fn) { setTimeout(() => { if (stillOpen(token)) fn(); }, ms); }

function gameOver(coins, text) {
  data.coins += coins;
  const p = pet();
  if (p) { addXp(5); p.happiness = clamp(p.happiness + 10); }
  refresh(); save();
  closeDialog();
  Sounds.play(coins > 3 ? "coin" : "bad");
  say(text + (coins ? ` You earned ${coins} coins.` : ""));
}

function answerButtons(area, options, onPick) {
  area.innerHTML = "";
  const box = el("div", "choices");
  const btns = options.map((o, i) => button(`${i + 1}. ${o}`, () => onPick(i)));
  box.append(...btns);
  area.append(box);
  numberHandler = (i) => { if (btns[i] && !btns[i].disabled) onPick(i); };
  return btns;
}

function entryGame(title, intro, onSubmit) {
  const g = gameDialog(title);
  g.q.textContent = intro;
  const form = el("form", "entry-row");
  const input = el("input");
  input.id = "answer-" + g.token;
  input.autocomplete = "off";
  input.setAttribute("autocapitalize", "off");
  input.setAttribute("aria-label", "Your answer");
  const ok = el("button", "", "Submit"); ok.type = "submit";
  form.append(input, ok);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const t = input.value.trim();
    input.value = "";
    if (t) onSubmit(t);
    if (stillOpen(g.token)) input.focus();
  });
  g.area.append(form);
  g.input = input;
  focusLater(input);
  say(intro);
  return g;
}

A.trivia = () => {
  const qs = sample(D.TRIVIA, 10);
  const g = gameDialog("Pet Trivia");
  const st = { i: 0, score: 0, locked: false };
  const show = () => {
    if (st.i >= qs.length) {
      data.trivia_best = Math.max(data.trivia_best, st.score);
      gameOver(st.score * 5, `Trivia finished! You got ${st.score} out of 10. Your best is ${data.trivia_best}.`);
      return;
    }
    const [text, opts] = qs[st.i];
    g.q.textContent = `Question ${st.i + 1} of 10: ${text}`;
    g.fb.textContent = "";
    const btns = answerButtons(g.area, opts, choose1);
    st.locked = false;
    focusLater(btns[0]);
    say(`Question ${st.i + 1}. ${text} ` + opts.map((o, n) => `${n + 1}: ${o}.`).join(" "));
  };
  const choose1 = (i) => {
    if (st.locked) return;
    st.locked = true;
    const [, opts, ans] = qs[st.i];
    let msg;
    if (i === ans) { st.score++; msg = `Correct! ${opts[ans]}.`; Sounds.play("good"); } else { msg = `Not quite. The answer is ${opts[ans]}.`; Sounds.play("bad"); }
    g.fb.textContent = msg;
    say(msg);
    st.i++;
    later(g.token, 2200, show);
  };
  show();
};

A.treatHunt = () => {
  const secret = rand(20) + 1;
  let tries = 0;
  const name = pet() ? pet().name : "Your pet";
  const g = entryGame("Treat Hunt",
    `${name} hid a treat in one of 20 boxes, numbered 1 to 20. You have 6 guesses. Type a number.`, (t) => {
      const n = Number(t);
      let msg;
      if (!Number.isInteger(n) || n < 1 || n > 20) msg = "Please type a number from 1 to 20.";
      else {
        tries++;
        const left = 6 - tries;
        if (n === secret) { gameOver(12 - tries, `You found the treat in box ${secret} in ${tries} ${tries === 1 ? "try" : "tries"}! ${name} is thrilled.`); return; }
        if (left === 0) { gameOver(1, `Out of guesses. The treat was in box ${secret}. Here is a coin for trying.`); return; }
        msg = `Not in box ${n}. Try ${secret > n ? "higher" : "lower"}. ${left} guesses left.`;
      }
      g.fb.textContent = msg;
      say(msg);
    });
  g.input.inputMode = "numeric";
};

A.hide = () => {
  if (!needPet()) return;
  const p = pet();
  const places = sample(D.HIDE_PLACES, 6);
  const spot = rand(6);
  let tries = 0;
  const g = gameDialog("Hide and Seek");
  const intro = `${p.name} is hiding! You have 3 tries. Where could ${pronouns(p).they} be?`;
  g.q.textContent = intro;
  const btns = answerButtons(g.area, places.map((pl) => `Look ${pl}`), (i) => {
    tries++;
    if (i === spot) { gameOver(12 - 3 * tries, `Found ${p.name} ${places[spot]}! ${D.SPECIES[p.species].sound}`); return; }
    btns[i].disabled = true;
    if (tries >= 3) { gameOver(1, `${p.name} pops out from ${places[spot]}. Surprise!`); return; }
    const msg = `Not ${places[i]}. ` + (Math.abs(i - spot) === 1 ? "You hear a giggle nearby!" : "It is very quiet here.");
    g.fb.textContent = msg;
    say(msg);
    const next = btns.find((b) => !b.disabled);
    if (next && document.activeElement === btns[i]) next.focus();
  });
  focusLater(btns[0]);
  say(intro + " Choices: " + places.map((pl, n) => `${n + 1}, ${pl}`).join(", "));
};

A.simon = () => {
  const moves = ["Sit", "Spin", "Jump", "Roll"];
  const name = pet() ? pet().name : "Your pet";
  const g = gameDialog("Pet Says");
  const st = { seq: [rand(4)], pos: 0, input: false };
  const ready = button("I'm ready, hide the moves", () => startInput());
  const holder = el("div");
  g.area.append(ready, holder);
  const btns = answerButtons(holder, moves, (i) => press(i));
  const setEnabled = (on) => btns.forEach((b) => { b.disabled = !on; });

  const showRound = () => {
    const text = `Round ${st.seq.length}. ${name} says: ${st.seq.map((i) => moves[i]).join(", ")}. Remember the order!`;
    g.q.textContent = text;
    g.fb.textContent = "";
    st.pos = 0; st.input = false;
    setEnabled(false);
    ready.hidden = false;
    focusLater(ready);
    say(text);
  };
  const startInput = () => {
    st.input = true;
    g.q.textContent = `Now repeat the ${st.seq.length} moves in order.`;
    say(g.q.textContent);
    ready.hidden = true;
    setEnabled(true);
    focusLater(btns[0]);
  };
  const press = (i) => {
    if (!st.input) return;
    if (i !== st.seq[st.pos]) {
      const rounds = st.seq.length - 1;
      gameOver(rounds * 3, `Oops! That was ${moves[i]}, but it should be ${moves[st.seq[st.pos]]}. You remembered ${plural(rounds, "round")}.`);
      return;
    }
    st.pos++;
    if (st.pos === st.seq.length) {
      if (st.seq.length >= 10) { gameOver(35, "Incredible memory! You beat all 10 rounds!"); return; }
      st.seq.push(rand(4));
      st.input = false;
      say("Perfect!");
      later(g.token, 1200, showRound);
    } else {
      g.fb.textContent = `${moves[i]}, ${st.pos} of ${st.seq.length}`;
      say(moves[i]);
    }
  };
  showRound();
};

A.rps = () => {
  const name = pet() ? pet().name : "Your pet";
  const opts = ["Rock", "Paper", "Scissors"];
  const st = { you: 0, pet: 0 };
  const g = gameDialog("Rock Paper Scissors");
  const intro = `Best of five against ${name}! First to 3 wins. Pick Rock, Paper or Scissors.`;
  g.q.textContent = intro;
  const btns = answerButtons(g.area, opts, (i) => {
    const pp = rand(3);
    let res;
    if (i === pp) res = "It's a tie!";
    else if ((i - pp + 3) % 3 === 1) { st.you++; res = "You win this round!"; }
    else { st.pet++; res = `${name} wins this round!`; }
    const msg = `You chose ${opts[i]}. ${name} chose ${opts[pp]}. ${res} Score: you ${st.you}, ${name} ${st.pet}.`;
    if (st.you === 3) { gameOver(15, `${msg} You win the match!`); return; }
    if (st.pet === 3) { gameOver(3, `${msg} ${name} wins the match! Good game.`); return; }
    g.fb.textContent = msg;
    say(msg);
  });
  focusLater(btns[0]);
  say(intro);
};

A.scramble = () => {
  const words = sample(D.SCRAMBLE_WORDS, 5);
  const st = { i: 0, score: 0, hint: false };
  const scramble = (w) => {
    let s = w;
    while (s === w) s = sample(w.split(""), w.length).join("");
    return s;
  };
  let g;
  const prompt = () => {
    const s = scramble(words[st.i]).toUpperCase();
    const text = `Word ${st.i + 1} of 5. Unscramble: ${s}. Letters: ${s.split("").join(", ")}. Type hint for a clue.`;
    g.q.textContent = text;
    say(text);
  };
  g = entryGame("Word Scramble", "Unscramble pet words!", (t) => {
    const w = words[st.i];
    if (t.toLowerCase() === "hint") {
      st.hint = true;
      const msg = `The word starts with ${w[0].toUpperCase()} and has ${w.length} letters.`;
      g.fb.textContent = msg; say(msg); return;
    }
    let msg;
    if (t.toLowerCase() === w) { st.score += st.hint ? 1 : 2; msg = `Yes! The word was ${w}.`; }
    else msg = `Good try. The word was ${w}.`;
    st.i++; st.hint = false;
    if (st.i >= words.length) { gameOver(st.score * 2, `${msg} Word Scramble done! Points: ${st.score}.`); return; }
    g.fb.textContent = msg; say(msg);
    later(g.token, 1800, prompt);
  });
  later(g.token, 1500, prompt);
};

A.math = () => {
  const st = { i: 0, score: 0, ans: 0 };
  let g;
  const prompt = () => {
    let a = rand(12) + 1, b = rand(12) + 1;
    const kind = pick(["+", "-", "×"]);
    if (kind === "-" && b > a) [a, b] = [b, a];
    st.ans = kind === "+" ? a + b : kind === "-" ? a - b : a * b;
    const spoken = { "+": "plus", "-": "minus", "×": "times" }[kind];
    g.q.textContent = `Snack ${st.i + 1} of 10: What is ${a} ${kind} ${b}?`;
    g.q.setAttribute("aria-label", `Snack ${st.i + 1} of 10: What is ${a} ${spoken} ${b}?`);
    say(`Snack ${st.i + 1}. What is ${a} ${spoken} ${b}?`);
  };
  g = entryGame("Math Snacks", "Solve math problems to earn snacks!", (t) => {
    const n = Number(t);
    if (!Number.isFinite(n) || t === "") { g.fb.textContent = "Please type a number."; say("Please type a number."); return; }
    let msg;
    if (n === st.ans) { st.score++; msg = "Correct! Crunch, a snack for your pet."; } else msg = `Not quite, it was ${st.ans}.`;
    st.i++;
    if (st.i >= 10) {
      if (pet()) pet().fullness = clamp(pet().fullness + st.score * 2);
      gameOver(st.score * 2, `${msg} Math Snacks done! ${st.score} out of 10.`);
      return;
    }
    g.fb.textContent = msg; say(msg);
    later(g.token, 1500, prompt);
  });
  g.input.inputMode = "numeric";
  later(g.token, 1500, prompt);
};

// ------------------------------------------------------------------ Pet Shop
function buildShop() {
  const list = $("shop-list");
  list.innerHTML = "";
  const section = (title) => {
    const h = el("h3", "shop-head", title);
    const grid = el("div", "grid");
    list.append(h, grid);
    return grid;
  };
  const rare = section("Rare pets to adopt");
  for (const [sp, info] of Object.entries(D.SPECIES)) {
    if (!("price" in info)) continue;
    rare.append(button(`${info.emoji} Unlock ${sp}: ${info.price} coins. ${info.about}`, () => buyPet(sp)));
  }
  const kinds = [["food", "Food"], ["toy", "Toys (never run out)"], ["care", "Care items"], ["wear", "Clothes for dress up"]];
  for (const [kind, title] of kinds) {
    const grid = section(title);
    for (const [name, k, price, eff] of D.SHOP) {
      if (k !== kind) continue;
      const desc = Object.entries(eff).map(([s, v]) => `${STAT_LABEL[s]} ${v > 0 ? "+" : ""}${v}`).join(", ");
      grid.append(button(`Buy ${name}: ${price} coins.` + (desc ? ` ${desc}.` : ""), () => buy(name)));
    }
  }
}

function buy(name) {
  const [, kind, price] = SHOP_BY_NAME[name];
  if (kind === "wear" && data.owned_wear.includes(name)) { say(`You already own the ${name}. Use Dress up on the Play page.`); return; }
  if (data.coins < price) { say(`The ${name} costs ${price} coins. You have ${data.coins}. Play games to earn more!`); return; }
  data.coins -= price;
  if (kind === "wear") data.owned_wear.push(name);
  else data.inventory[name] = (data.inventory[name] || 0) + 1;
  refresh(); save();
  Sounds.play("cash");
  say(`You bought the ${name}. You have ${data.coins} coins left.`);
}

function buyPet(sp) {
  const price = D.SPECIES[sp].price;
  if (data.unlocked.includes(sp)) { say(`You already unlocked the ${sp}. Adopt one on the Pets page.`); return; }
  if (data.coins < price) { say(`The ${sp} costs ${price} coins. You have ${data.coins}. Play games and keep your daily streak to earn more!`); return; }
  data.coins -= price;
  data.unlocked.push(sp);
  refresh(); save();
  say(`You unlocked the ${sp}!`);
  A.adopt(sp);
}

A.bag = () => {
  const items = Object.entries(data.inventory).filter(([, c]) => c > 0).map(([n, c]) => `${c} ${n}`).concat(data.owned_wear);
  say("Your bag has: " + (items.length ? items.join(", ") : "nothing yet") + `. Coins: ${data.coins}.`);
};

// ------------------------------------------------------------------ pets
A.adopt = async (species) => {
  if (typeof species !== "string") {
    const names = Object.keys(D.SPECIES).filter((s) => !("price" in D.SPECIES[s]) || data.unlocked.includes(s));
    const locked = Object.keys(D.SPECIES).length - names.length;
    const more = locked ? ` ${locked} rare pets can be unlocked in the Pet Shop.` : "";
    const i = await choose("Adopt a pet", "Which kind of pet would you like to adopt?" + more,
      names.map((s) => `${D.SPECIES[s].emoji} ${s}: ${D.SPECIES[s].about}`));
    if (i === null) return;
    species = names[i];
  }
  const g = await choose("Girl or boy", `Is your new ${species} a girl or a boy?`, ["♀ Girl", "♂ Boy"]);
  if (g === null) return;
  const gender = g === 0 ? "girl" : "boy";
  const name = await askText("Name your pet", `You get to pick the name! What will you name your new ${gender} ${species}?`);
  if (!name) return;
  data.pets.push(newPet(name.slice(0, 30), species, gender));
  data.active = data.pets.length - 1;
  refresh(); save();
  showTab("home");
  Sounds.play("levelup");
  const w = pronouns(pet());
  say(`Welcome home, ${name}, your ${gender} ${species}! ${D.SPECIES[species].sound} Take good care of ${w.them}. ${w.Their} favorite food is ${D.SPECIES[species].food}.`);
};

A.switchPet = async () => {
  if (data.pets.length < 2) {
    say(`You have ${data.pets.length ? "one pet" : "no pets"}. Adopt more pets on the Pets page with Adopt a new pet. You can have as many as you like!`);
    return;
  }
  const i = await choose("Switch pet", "Which pet do you want to play with?",
    data.pets.map((p) => `${D.SPECIES[p.species].emoji} ${p.name}, ${p.gender || ""} ${p.species}, ${mood(p)}`));
  if (i === null) return;
  data.active = i; refresh(); save();
  say(`You are now playing with ${pet().name}.`);
};

A.rename = async () => {
  if (!pet()) { needPet(); return; }
  const name = await askText("Rename", `New name for ${pet().name}?`, pet().name);
  if (!name) return;
  pet().name = name.slice(0, 30);
  refresh(); save();
  say(`Your pet is now called ${name}.`);
};

A.setGender = async () => {
  if (!pet()) { needPet(); return; }
  const g = await choose("Girl or boy", `Is ${pet().name} a girl or a boy?`, ["♀ Girl", "♂ Boy"]);
  if (g === null) return;
  pet().gender = g === 0 ? "girl" : "boy";
  refresh(); save();
  say(`${pet().name} is a ${pet().gender}.`);
};

A.release = async () => {
  const p = pet();
  if (!p) { needPet(); return; }
  const i = await choose("Say goodbye", `Send ${p.name} to live on a happy farm? This cannot be undone.`,
    [`No, keep ${p.name}`, `Yes, say goodbye to ${p.name}`]);
  if (i !== 1) { say(`Okay, ${pronouns(p).they} ${pronouns(p).are} staying with you.`); return; }
  data.pets.splice(data.active, 1);
  data.active = 0;
  refresh(); save();
  say(`${p.name} waved goodbye and ran off to a big happy farm.`);
};

A.help = () => alertBox("How to play Pet Pals",
  "Adopt a pet in the Pets section: pick the kind of pet, girl or boy, and its name. You can have many pets. " +
  "Keep your pet healthy on the Care page: feed, water, bath, brush, naps and vet visits. " +
  "Play together on the Play page: fetch, walks, tricks, dancing and dress up. " +
  "Play games on the Games page to earn coins, then spend them in the Pet Shop, where you can also unlock rare pets. " +
  "Needs go down slowly over time, so check in often. Visit every day to grow your daily streak and earn bonus coins. " +
  "Use Read status on the Home page any time to hear how your pet is doing.");

// ------------------------------------------------------------------ settings
function applySettings() {
  document.documentElement.classList.toggle("large", !!data.large_text);
  document.documentElement.classList.toggle("contrast", !!data.contrast);
  $("opt-speech").checked = !!data.speech;
  $("opt-large").checked = !!data.large_text;
  $("opt-contrast").checked = !!data.contrast;
  $("opt-sounds").checked = !!data.sounds;
  Sounds.setEnabled(!!data.sounds);
  $("opt-rate").value = data.rate || 1;
  $("rate-out").textContent = `${Number(data.rate || 1).toFixed(1)} times normal speed`;
  $("opt-rate").setAttribute("aria-valuetext", $("rate-out").textContent);
}

function setupSettings() {
  const bind = (id, key, label) => $(id).addEventListener("change", (e) => {
    data[key] = e.target.checked;
    save(); applySettings();
    say(`${label} ${data[key] ? "on" : "off"}.`);
  });
  bind("opt-speech", "speech", "Pet Pals voice");
  bind("opt-large", "large_text", "Large text");
  bind("opt-contrast", "contrast", "High contrast");
  bind("opt-sounds", "sounds", "Sound effects");
  $("opt-rate").addEventListener("change", (e) => {
    data.rate = Number(e.target.value);
    save(); applySettings();
    if (data.speech) Speech.say("This is how fast I talk.");
  });
  if (!Speech.available()) {
    $("opt-speech").disabled = true;
    $("speech-hint").textContent = "This device has no built-in voice. TalkBack and VoiceOver still read everything.";
  }
}

// ------------------------------------------------------------------ start
// Android back button: close a pop-up, then go back to Home, then leave the app.
window.petPalsBack = () => {
  if (dlg.open) { cancelDialog(); return true; }
  if (currentTab() !== "home") { showTab("home"); return true; }
  return false;
};

document.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-act]");
  if (b && A[b.dataset.act]) { A[b.dataset.act](); return; }
  const t = e.target.closest("button[data-tab]");
  if (t) showTab(t.dataset.tab);
});

document.addEventListener("keydown", (e) => {
  if (dlg.open) return;
  if (e.key === "F1") { e.preventDefault(); A.help(); }
  else if (e.key === "F5") { e.preventDefault(); A.status(); }
  else if (e.key === "F7") { e.preventDefault(); A.daily(); }
  else if (e.key === "Escape") Speech.stop();
});

document.addEventListener("visibilitychange", () => {
  if (document.hidden) { save(); Speech.stop(); }
  else { data = load(); refresh(); tick(); }
});

async function start() {
  document.querySelectorAll("button[data-act], button[data-tab]").forEach((b) => setLabel(b, b.textContent.trim()));
  const h1 = document.querySelector("h1");
  setLabel(h1, h1.textContent.trim());
  setupLiveRegions();
  setupSettings();
  buildShop();
  const streakMsg = checkStreak();
  if (streakMsg) setTimeout(() => Sounds.play("streak"), 300);
  if (data.speech === null) {
    if (NATIVE) data.speech = !screenReaderOnNative();
    else if (Speech.available()) {
      const i = await choose("Welcome to Pet Pals!",
        "Should Pet Pals read messages out loud with its own voice? Choose No if you use VoiceOver or TalkBack.",
        ["Yes, read messages aloud", "No, I use a screen reader or want it quiet"]);
      data.speech = i === 0;
    } else data.speech = false;
    save();
  }
  applySettings();
  refresh();
  const quote = `Animal quote of the day: ${quoteOfTheDay()}`;
  if (!pet()) {
    showTab("pets", false);
    say(`Welcome to Pet Pals! Let's adopt your first pet. Press Adopt a new pet. ${streakMsg || ""} ${quote}`);
  } else {
    say(`Welcome back! ${streakMsg || ""} ${quote} ${summary()}`);
  }
  setInterval(tick, TICK_MS);
  if ("serviceWorker" in navigator && location.protocol === "https:" && !NATIVE) {
    navigator.serviceWorker.register("sw.js").catch(() => { /* offline mode not available */ });
  }
}

start();
