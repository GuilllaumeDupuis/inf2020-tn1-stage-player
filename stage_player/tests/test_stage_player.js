/* Suite Node.js INF2020 TN1 : parite des 22 cas (M1 + M3) + benchmarks JS. */
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { performance } = require("perf_hooks");

const M1 = require("../web/m1_showlist.js");
const M3 = require("../web/m3_scheduler.js");

const MERCREDI_DIR = path.resolve(__dirname, "..", "..", "src", "Mercredi");

function loadMercrediWeb() {
  const files = fs.readdirSync(MERCREDI_DIR).sort();
  const csvBuf = fs.readFileSync(path.join(MERCREDI_DIR, "showlist mercredi.csv"));
  const csvText = M1.decodeCsvBuffer(csvBuf);
  const mp3Entries = files.map((name) => ({ name, url: "blob:" + name }));
  return M1.buildShowlist(csvText, mp3Entries, "Mercredi", "showlist mercredi.csv");
}

const tests = [];
const test = (name, fn) => tests.push({ name, fn });

test("T1.1 Chargement Mercredi (16 cues, 14 MP3, 2 animations)", () => {
  const sh = loadMercrediWeb();
  assert.strictEqual(sh.cues.length, 16);
  assert.strictEqual(sh.cues.filter((c) => c.kind === "audio" && c.status === "OK").length, 14);
  assert.strictEqual(sh.cues.filter((c) => c.kind === "animation").length, 2);
});

test("T1.2-T1.5 Windows-1252, heritage Chouchoune, ignore non-MP3, duree vide intro", () => {
  const sh = loadMercrediWeb();
  assert.strictEqual(sh.cues[1].title, "Mix Ella Fitzgerald");
  assert.strictEqual(sh.cues[2].title, "Chouchoune");
  assert.strictEqual(sh.cues[15].title, "Chouchoune");
  assert.strictEqual(sh.cues[0].duration_s, null);
  assert(!sh.cues.some((c) => c.filename.endsWith(".pdf")));
});

test("T1.6-T1.8 MP3 manquant, doublon et RAFRAICHIR", () => {
  const csv = "#;Artiste;Chanson;Durée\n01;A;Un;00:01:00\n02;B;Deux;00:02:00\n";
  const sh1 = M1.buildShowlist(csv, [{ name: "02-a.mp3", url: "u1" }, { name: "02-b.mp3", url: "u2" }], "Test", "s.csv");
  assert.strictEqual(sh1.cues[0].alert, "MP3 MANQUANT");
  assert.strictEqual(sh1.cues[1].alert, "DOUBLON 02");
  const etat = M3.creerEtat(sh1.cues);
  const sh2 = M1.buildShowlist(csv, [{ name: "01-ok.mp3", url: "u0" }, { name: "02-a.mp3", url: "u1" }], "Test", "s.csv");
  M3.commander(etat, "RAFRAICHIR", sh2.cues, 1.0);
  assert.strictEqual(etat.cues[0].status, "OK");
  assert.strictEqual(etat.cues[1].status, "OK");
});

test("T2.1-T2.3 PLAY/PAUSE/STOP, PREC/SUIVANT, FADE-OUT court vs appui long", () => {
  const sh = loadMercrediWeb();
  const etat = M3.creerEtat(sh.cues);
  M3.commander(etat, "PLAY", null, 10);
  M3.mettreAJour(etat, 22.5);
  M3.commander(etat, "PAUSE", null, 22.5);
  assert.strictEqual(etat.ecoule, 12.5);
  M3.commander(etat, "PLAY", null, 30);
  M3.mettreAJour(etat, 32.5);
  assert.strictEqual(etat.ecoule, 15.0);
  M3.commander(etat, "SUIVANT", null, 33);
  assert.deepStrictEqual([etat.index, etat.statut], [1, "PLAYING"]);
  M3.commander(etat, "FADE_CLIC", null, 34);
  assert.strictEqual(etat.statut, "PLAYING");
  M3.commander(etat, "FADE_CLIC", null, 35);
  assert.strictEqual(etat.statut, "FADING");
  M3.mettreAJour(etat, 38);
  assert.strictEqual(etat.statut, "GAP_WAIT");
  M3.commander(etat, "STOP", null, 39);
  assert.deepStrictEqual([etat.statut, etat.ecoule], ["STOPPED", 0]);
});

test("T2.4-T2.7 Modes AUTO 2s / 0s / MANUEL, securite micro animation, MP3 manquant", () => {
  const sh = loadMercrediWeb();
  const etat = M3.creerEtat(sh.cues);
  M3.commander(etat, "MODE", "AUTO_0S", 0);
  M3.commander(etat, "SELECT", 3, 0);
  M3.commander(etat, "PLAY", null, 0);
  M3.mettreAJour(etat, 5, true);
  assert.deepStrictEqual([etat.index, etat.statut], [4, "PLAYING"]);
  M3.commander(etat, "MODE", "MANUEL", 6);
  M3.mettreAJour(etat, 7, true);
  assert.deepStrictEqual([etat.index, etat.statut], [5, "WAIT_PLAY"]);
  M3.commander(etat, "SELECT", 2, 10);
  M3.commander(etat, "PLAY", null, 10);
  M3.mettreAJour(etat, 250);
  assert.strictEqual(etat.statut, "OVERTIME");
  M3.commander(etat, "PLAY", null, 260);
  assert.deepStrictEqual([etat.index, etat.statut], [3, "PLAYING"]);
  const eMiss = M3.creerEtat([{ seq: "05", kind: "audio", duration_s: 10, mp3_path: null, status: "MISSING", alert: "MP3 MANQUANT" }]);
  M3.commander(eMiss, "PLAY", null, 0);
  assert.strictEqual(eMiss.alerte_ui, "MP3 MANQUANT");
});

test("T3.1-T3.6 Horloge monotone sous charge CPU, alerte 15s, overtime ambre/rouge, 10:19, fin", () => {
  const sh = loadMercrediWeb();
  const etat = M3.creerEtat(sh.cues);
  const t0 = performance.now() / 1000;
  M3.commander(etat, "SELECT", 2, t0);
  M3.commander(etat, "PLAY", null, t0);
  let acc = 0;
  for (let i = 0; i < 400000; i += 1) acc += i * i;
  assert(acc > 0);
  const t1 = performance.now() / 1000;
  M3.mettreAJour(etat, t1);
  assert(Math.abs(etat.ecoule - (t1 - t0)) < 0.005);
  M3.mettreAJour(etat, t0 + 240);
  M3.mettreAJour(etat, t0 + 245.05);
  assert.deepStrictEqual([M3.calculerChronos(etat).restant_str, M3.calculerChronos(etat).niveau], ["+00:05", "amber"]);
  M3.mettreAJour(etat, t0 + 256.05);
  assert.deepStrictEqual([M3.calculerChronos(etat).restant_str, M3.calculerChronos(etat).niveau], ["+00:16", "red"]);
  assert.strictEqual(M3.formaterTemps(sh.cues[5].duration_s), "10:19");
  M3.commander(etat, "SELECT", 15, 0);
  M3.commander(etat, "PLAY", null, 0);
  M3.mettreAJour(etat, 180);
  M3.commander(etat, "PLAY", null, 185);
  assert.strictEqual(etat.statut, "FINISHED");
});

test("v1.1 warn_ratio dynamique et mode MANUEL sur animation / standby", () => {
  const sh = loadMercrediWeb();
  const etat = M3.creerEtat(sh.cues);
  assert.strictEqual(M3.calculerChronos(etat).warn_ratio, 0.0);
  M3.commander(etat, "SELECT", 3, 0);
  assert(Math.abs(M3.calculerChronos(etat).warn_ratio - 15 / 312) < 1e-4);
  M3.commander(etat, "MODE", "MANUEL", 0);
  M3.commander(etat, "SELECT", 1, 0);
  assert.strictEqual(etat.statut, "WAIT_PLAY");
  assert.strictEqual(M3.calculerChronos(etat).clignote, true);
  M3.commander(etat, "SUIVANT", null, 1);
  assert.deepStrictEqual([etat.index, etat.statut], [2, "PLAYING"]);
  M3.commander(etat, "STOP", null, 2);
  assert.strictEqual(etat.statut, "STOPPED");
  M3.commander(etat, "SUIVANT", null, 3);
  assert.deepStrictEqual([etat.index, etat.statut], [3, "WAIT_PLAY"]);
  M3.commander(etat, "SELECT", 1, 4);
  M3.commander(etat, "PLAY", null, 4);
  M3.mettreAJour(etat, 5, true);
  assert.deepStrictEqual([etat.index, etat.statut], [2, "PLAYING"]);
});

test("v1.2 chargement Jeudi (Restaurant chez Jimmy's, 10 cues, heritage & entracte)", () => {
  const jeudiDir = path.resolve(__dirname, "..", "..", "src", "Jeudi");
  const files = fs.readdirSync(jeudiDir).sort();
  const csvBuf = fs.readFileSync(path.join(jeudiDir, "showlist jeudi.csv"));
  const mp3Entries = files.map((name) => ({ name, url: "blob:" + name }));
  const sh = M1.buildShowlist(M1.decodeCsvBuffer(csvBuf), mp3Entries, "Jeudi", "showlist jeudi.csv");
  assert.deepStrictEqual([sh.title, sh.date, sh.venue], ["Jeudi", "2026-12-17", "Restaurant chez Jimmy's"]);
  assert.strictEqual(sh.cues.length, 10);
  assert.strictEqual(sh.cues.filter((c) => c.kind === "audio" && c.status === "OK").length, 7);
  assert.strictEqual(sh.cues[2].title, "Michel Dorion");
  assert.deepStrictEqual([sh.cues[5].kind, sh.cues[5].title], ["entracte", "Entracte 15 min"]);
  assert.strictEqual(sh.cues[9].title, "Chouchoune");
});

test("v1.2 blocage explicite multi-CSV (src/Vendredi)", async () => {
  const vendrediDir = path.resolve(__dirname, "..", "..", "src", "Vendredi");
  const files = fs.readdirSync(vendrediDir).sort().map((name) => ({
    name,
    webkitRelativePath: "Vendredi/" + name,
    arrayBuffer: async () => fs.readFileSync(path.join(vendrediDir, name)).buffer
  }));
  await assert.rejects(() => M1.readFromFileList(files, []), /Plusieurs fichiers \.csv/);
});

(async () => {
  let passed = 0;
  for (const t of tests) {
    await t.fn();
    passed += 1;
    console.log("PASS:", t.name);
  }

  const b0 = performance.now();
  const shBench = loadMercrediWeb();
  const msM1 = performance.now() - b0;
  const eBench = M3.creerEtat(shBench.cues);
  M3.commander(eBench, "PLAY", null, 0);
  const b1 = performance.now();
  for (let i = 0; i < 10000; i += 1) {
    M3.mettreAJour(eBench, i * 0.001);
    M3.calculerChronos(eBench);
  }
  const msTicks = performance.now() - b1;
  console.log(`\n[BENCH JS] ${passed}/${tests.length} OK | M1 ingestion: ${msM1.toFixed(2)} ms | 10k ticks M3: ${msTicks.toFixed(2)} ms`);
})().catch((err) => { console.error(err); process.exit(1); });
