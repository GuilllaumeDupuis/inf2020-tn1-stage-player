/* Automatisation Chrome DevTools (CDP) + ffmpeg : validation DOM/audio reelle et captures Web. */
import assert from "node:assert";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const WEB_DIR = path.join(ROOT, "web");
const MERCREDI_DIR = path.resolve(ROOT, "..", "src", "Mercredi");
const OUT_DIR = path.join(__dirname, "captures");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const MIME = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8" };

function startStaticServer() {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const clean = (req.url || "/").split("?")[0];
      const rel = clean === "/" ? "index.html" : clean.replace(/^\/+/, "");
      const fp = path.join(WEB_DIR, rel);
      if (!fp.startsWith(WEB_DIR) || !fs.existsSync(fp)) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { "Content-Type": MIME[path.extname(fp)] || "application/octet-stream" });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(0, "127.0.0.1", () => resolve(srv));
  });
}

async function connectCDP(port) {
  for (let i = 0; i < 40; i += 1) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === "page");
      if (page && page.webSocketDebuggerUrl) {
        const ws = new WebSocket(page.webSocketDebuggerUrl);
        await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
        let seq = 0;
        const pending = new Map();
        ws.onmessage = (ev) => {
          const msg = JSON.parse(ev.data);
          if (msg.id && pending.has(msg.id)) {
            const p = pending.get(msg.id);
            pending.delete(msg.id);
            msg.error ? p.rej(new Error(msg.error.message)) : p.res(msg.result);
          }
        };
        const send = (method, params = {}) => new Promise((res, rej) => {
          const id = ++seq;
          pending.set(id, { res, rej });
          ws.send(JSON.stringify({ id, method, params }));
        });
        return { ws, send };
      }
    } catch (_err) { /* retry */ }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("Impossible de joindre Chrome CDP");
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const srv = await startStaticServer();
  const httpPort = srv.address().port;
  const cdpPort = 9220 + Math.floor(Math.random() * 400);
  const userDir = fs.mkdtempSync(path.join(os.tmpdir(), "tn1_chrome_"));
  const chrome = spawn(CHROME_PATH, [
    "--headless=new", `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${userDir}`,
    "--window-size=1220,790", "--autoplay-policy=no-user-gesture-required", "--mute-audio", "--no-first-run"
  ], { stdio: "ignore" });

  try {
    const { ws, send } = await connectCDP(cdpPort);
    await send("Page.enable");
    await send("DOM.enable");
    await send("Runtime.enable");
    await send("Page.navigate", { url: `http://127.0.0.1:${httpPort}/index.html` });
    await sleep(600);

    const evalJs = async (expression) => {
      const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
      if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
      return r.result.value;
    };

    await evalJs("(() => { const el = document.getElementById('folderInput'); el.removeAttribute('webkitdirectory'); el.hidden = false; })()");
    const doc = await send("DOM.getDocument", { depth: -1 });
    const inp = await send("DOM.querySelector", { nodeId: doc.root.nodeId, selector: "#folderInput" });
    const files = fs.readdirSync(MERCREDI_DIR).sort().map((f) => path.join(MERCREDI_DIR, f));
    await send("DOM.setFileInputFiles", { nodeId: inp.nodeId, files });
    await sleep(400);
    await evalJs(`(() => {
      const el = document.getElementById('folderInput');
      el.hidden = true;
      if (document.querySelectorAll('#showlistRows .cue-row').length === 0 && el.files.length > 0) {
        el.dispatchEvent(new Event('change'));
      }
    })()`);
    await sleep(600);

    const count = await evalJs("document.querySelectorAll('#showlistRows .cue-row').length");
    assert.strictEqual(count, 16, "16 lignes attendues dans SHOW LIST");

    const clip = await evalJs("(() => { const r = document.querySelector('.stage-shell').getBoundingClientRect(); return { x: Math.max(0, r.x - 10), y: Math.max(0, r.y - 10), width: r.width + 20, height: r.height + 20, scale: 1 }; })()");
    const saveShot = async (name) => {
      const { data } = await send("Page.captureScreenshot", { format: "png", clip });
      fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, "base64"));
    };

    // Validation bug 4 : piste 04 -> clic 00 **INTRO** reste sur 00 et resout la duree
    await evalJs("document.querySelectorAll('#showlistRows .cue-row')[5].click(); document.getElementById('btnPlay').click();");
    await sleep(450);
    assert((await evalJs("document.getElementById('cueTitle').textContent")).startsWith("04 •"));
    await evalJs("document.querySelectorAll('#showlistRows .cue-row')[0].click();");
    await sleep(600);
    const introCheck = await evalJs("({ title: document.getElementById('cueTitle').textContent, dur: document.querySelector('#showlistRows .cue-row .cue-dur').textContent, warnW: document.getElementById('warnZone').style.width })");
    assert(introCheck.title.startsWith("00 •"), "00 INTRO ne doit pas sauter a 01: " + introCheck.title);
    assert.strictEqual(introCheck.dur, "01:02", "Duree audio 00 doit etre resolue");
    assert(parseFloat(introCheck.warnW) > 20, "Zone -0:15 dynamique sur 00 (~24%): " + introCheck.warnW);
    await saveShot("web_02_intro_warn24.png");

    // Validation bug 1 : SUIVANT pendant lecture -> 01 en lecture directe, puis 02
    await evalJs("document.getElementById('btnNext').click();");
    await sleep(400);
    assert((await evalJs("document.getElementById('cueTitle').textContent")).startsWith("01 •"));
    assert.strictEqual(await evalJs("document.getElementById('btnPlay').classList.contains('flash')"), false);
    await evalJs("document.querySelectorAll('#showlistRows .cue-row')[3].click();");
    await sleep(1100);
    await saveShot("web_01_playback.png");

    // Validation bug 6 : mode MANUEL + SUIVANT sur animation (demarre chrono) puis sur 02 (PLAY clignote)
    await evalJs("document.querySelector('[data-mode=\"MANUEL\"]').click(); document.getElementById('btnStop').click(); document.querySelectorAll('#showlistRows .cue-row')[1].click();");
    await sleep(250);
    assert.strictEqual(await evalJs("document.getElementById('btnPlay').classList.contains('flash')"), true);
    await evalJs("document.getElementById('btnNext').click();");
    await sleep(1200);
    const animElapsed = await evalJs("document.getElementById('elapsedTime').textContent");
    assert.notStrictEqual(animElapsed, "00:00", "Chrono animation doit demarrer automatiquement");
    await evalJs("document.getElementById('btnStop').click(); document.getElementById('btnNext').click();");
    await sleep(300);
    assert.strictEqual(await evalJs("document.getElementById('btnPlay').classList.contains('flash')"), true);
    await saveShot("web_03_manual_standby.png");

    // Generation video MP4 via captures cadencees CDP -> ffmpeg
    const frameDir = fs.mkdtempSync(path.join(os.tmpdir(), "tn1_webframes_"));
    try {
      const actions = [
        [10, "document.querySelector('[data-mode=\"AUTO_2S\"]').click(); document.querySelectorAll('#showlistRows .cue-row')[3].click(); document.getElementById('btnPlay').click();"],
        [15, "document.getElementById('btnNext').click();"],
        [15, "document.querySelectorAll('#showlistRows .cue-row')[0].click();"],
        [15, "document.querySelector('[data-mode=\"MANUEL\"]').click(); document.getElementById('btnStop').click(); document.querySelectorAll('#showlistRows .cue-row')[1].click();"],
        [15, "document.getElementById('btnNext').click();"],
        [20, "document.getElementById('btnStop').click(); document.getElementById('btnNext').click();"],
        [15, "document.getElementById('btnPlay').click();"]
      ];
      let fIdx = 0;
      for (const [nFrames, js] of actions) {
        await evalJs(js);
        for (let k = 0; k < nFrames; k += 1) {
          const { data } = await send("Page.captureScreenshot", { format: "png", clip });
          fs.writeFileSync(path.join(frameDir, `f_${String(fIdx++).padStart(4, "0")}.png`), Buffer.from(data, "base64"));
          await sleep(80);
        }
      }
      execFileSync("ffmpeg", [
        "-y", "-framerate", "10", "-i", path.join(frameDir, "f_%04d.png"),
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-r", "30", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", path.join(OUT_DIR, "demo_web_stage_player.mp4")
      ], { stdio: "ignore" });
    } finally {
      fs.rmSync(frameDir, { recursive: true, force: true });
    }

    ws.close();
    console.log("Web CDP validation & captures OK:", fs.readdirSync(OUT_DIR), "| intro:", introCheck, "| animElapsed:", animElapsed);
  } finally {
    chrome.kill();
    srv.close();
    await sleep(300);
    fs.rmSync(userDir, { recursive: true, force: true });
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
