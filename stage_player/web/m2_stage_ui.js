/* Module 2 : Controleur audio HTML5 et mise a jour DOM haute visibilite. */
(function () {
  const M1 = window.M1Showlist, M3 = window.M3Scheduler;
  const audio = new Audio();
  let dirHandle = null, objectUrls = [], show = { title: "Aucun dossier charge", cues: [] };
  let etat = M3.creerEtat([]), audioEnded = false, fadeTimer = null, longTriggered = false, prevIdx = 0;
  const el = (id) => document.getElementById(id);

  audio.addEventListener("loadedmetadata", () => {
    const cue = etat.cues[etat.index];
    if (cue && cue.duration_s == null && Number.isFinite(audio.duration)) {
      cue.duration_s = audio.duration;
      const durEl = el("showlistRows").children[etat.index]?.querySelector(".cue-dur");
      if (durEl && !cue.alert) durEl.textContent = M3.formaterTemps(cue.duration_s);
    }
  });
  audio.addEventListener("ended", () => {
    if (etat.statut === "PLAYING" || etat.statut === "FADING") audioEnded = true;
  });

  function executerCommandesAudio() {
    for (const cmd of etat.commandes) {
      if (cmd[0] === "PLAY") {
        const cue = etat.cues[cmd[1]];
        audio.src = cue.mp3_path;
        audio.volume = 1.0;
        audio.play().catch((err) => {
          etat.statut = "WAIT_PLAY";
          etat.alerte_ui = "Erreur audio : " + err.message;
        });
      } else if (cmd[0] === "PAUSE") audio.pause();
      else if (cmd[0] === "UNPAUSE") audio.play().catch(() => {});
      else if (cmd[0] === "STOP") { audio.pause(); audio.currentTime = 0; }
      else if (cmd[0] === "VOL") audio.volume = Math.max(0, Math.min(1, cmd[1]));
    }
    etat.commandes.length = 0;
  }

  function applyShow(res, reset = false) {
    objectUrls = res.urls;
    show = res.show;
    if (reset) {
      audio.pause();
      audio.currentTime = 0;
      etat = M3.creerEtat(show.cues);
      prevIdx = 0;
    } else M3.commander(etat, "RAFRAICHIR", show.cues);
    renderShowlist();
  }

  async function chargerOuRafraichir(forcePick) {
    try {
      if (typeof window.showDirectoryPicker === "function" && (!dirHandle || forcePick)) {
        dirHandle = await window.showDirectoryPicker();
      }
      if (dirHandle) return applyShow(await M1.readFromDirHandle(dirHandle, objectUrls), forcePick);
      el("folderInput").value = "";
      el("folderInput").click();
    } catch (err) {
      if (err.name === "AbortError") return;
      etat.alerte_ui = err.message;
      if (!err.message.includes(".csv")) {
        el("folderInput").value = "";
        el("folderInput").click();
      }
    }
  }

  function renderShowlist() {
    const list = el("showlistRows");
    list.innerHTML = "";
    etat.cues.forEach((c, k) => {
      const row = document.createElement("button");
      row.type = "button";
      row.className = "cue-row" + (k === etat.index ? " active" : k < etat.index ? " past" : "") + (c.kind !== "audio" ? " non-audio" : "");
      const sub = c.kind !== "audio" ? "Segment sans audio • attente PLAY en fin" : (c.alert || c.filename || "—");
      const dur = c.alert || (c.duration_s != null ? M3.formaterTemps(c.duration_s) : "--:--");
      const titre = c.title ? `${c.artist} — ${c.title}` : c.artist;
      row.innerHTML = `<span class="cue-seq">${c.seq}</span>`
        + `<span class="cue-meta"><strong>${titre}</strong><small class="${c.alert ? "err" : ""}">${sub}</small></span>`
        + `<span class="cue-dur ${c.alert ? "err" : ""}">${dur}</span>`;
      row.addEventListener("click", () => M3.commander(etat, "SELECT", k));
      list.appendChild(row);
    });
  }

  function renderUI(nowSec) {
    const cue = etat.cues[etat.index] || { seq: "--", kind: "audio", artist: "", title: "Charger un dossier", filename: "", alert: "" };
    const ch = M3.calculerChronos(etat);
    const titreAct = (cue.kind !== "audio" && cue.title) ? `${cue.artist} — ${cue.title}` : (cue.title || cue.artist);
    el("showTitle").textContent = "DRAG SHOW — " + show.title;
    el("cueTitle").textContent = `${cue.seq} • ${titreAct}`;
    const info = cue.alert || etat.alerte_ui || (
      cue.kind !== "audio" && cue.artist ? "Segment sans audio • attente PLAY en fin"
        : (cue.filename ? `${cue.artist} — ${cue.filename}`
          : (cue.artist || "Cliquez DOSSIER pour charger un spectacle (ex. src/Mercredi ou src/Jeudi)"))
    );
    el("cueSub").textContent = info;
    el("cueSub").className = "cue-sub" + ((cue.alert || etat.alerte_ui) ? " err" : "");
    el("elapsedTime").textContent = ch.ecoule_str;
    el("remainingTime").textContent = ch.restant_str;
    el("remainingTime").className = "chrono-val " + (ch.niveau || (ch.alerte_15s ? "amber" : ""));
    el("progressFill").style.width = `${(ch.ratio * 100).toFixed(2)}%`;
    el("progressFill").className = "progress-fill " + (ch.niveau || (ch.alerte_15s ? "amber" : ""));
    el("playhead").style.left = `${(ch.ratio * 100).toFixed(2)}%`;
    const showWarn = ch.warn_ratio > 0;
    el("warnZone").style.display = showWarn ? "block" : "none";
    el("warnTag").style.display = showWarn ? "block" : "none";
    if (showWarn) {
      const leftPct = Math.min(96.5, Math.max(3.5, (1 - ch.warn_ratio) * 100)).toFixed(2);
      el("warnZone").style.width = `${(ch.warn_ratio * 100).toFixed(2)}%`;
      el("warnTag").style.left = `${leftPct}%`;
    }
    el("btnPlay").classList.toggle("flash", ch.clignote);
    el("btnFadeSub").textContent = etat.fade_arme > nowSec ? "CONFIRMER ?" : "3 s • appui long";
    document.querySelectorAll(".mode-btn").forEach((b) => b.classList.toggle("active", b.dataset.mode === etat.mode));
    const rows = el("showlistRows").children;
    for (let k = 0; k < rows.length; k += 1) {
      rows[k].classList.toggle("active", k === etat.index);
      rows[k].classList.toggle("past", k < etat.index);
    }
    if (etat.index !== prevIdx) {
      prevIdx = etat.index;
      if (rows[etat.index]) rows[etat.index].scrollIntoView({ block: "nearest" });
    }
  }

  function tick() {
    const t = performance.now() / 1000;
    M3.mettreAJour(etat, t, audioEnded);
    audioEnded = false;
    executerCommandesAudio();
    renderUI(t);
    requestAnimationFrame(tick);
  }

  document.addEventListener("DOMContentLoaded", () => {
    [["btnPrec", "PREC"], ["btnPlay", "PLAY"], ["btnPause", "PAUSE"], ["btnStop", "STOP"], ["btnNext", "SUIVANT"]].forEach(([id, act]) => {
      el(id).addEventListener("click", () => M3.commander(etat, act));
    });
    document.querySelectorAll(".mode-btn").forEach((b) => b.addEventListener("click", () => M3.commander(etat, "MODE", b.dataset.mode)));
    el("btnFolder").addEventListener("click", () => chargerOuRafraichir(true));
    el("btnRefresh").addEventListener("click", () => chargerOuRafraichir(false));
    el("folderInput").addEventListener("change", async (e) => {
      if (!e.target.files.length) return;
      try { applyShow(await M1.readFromFileList(e.target.files, objectUrls), true); }
      catch (err) { etat.alerte_ui = err.message; }
    });
    const btnFade = el("btnFade");
    btnFade.addEventListener("pointerdown", () => {
      longTriggered = false;
      fadeTimer = setTimeout(() => { longTriggered = true; M3.commander(etat, "FADE_LONG"); }, M3.APPUI_LONG_S * 1000);
    });
    const endFadePress = (doShort) => { clearTimeout(fadeTimer); if (doShort && !longTriggered) M3.commander(etat, "FADE_CLIC"); };
    btnFade.addEventListener("pointerup", () => endFadePress(true));
    btnFade.addEventListener("pointerleave", () => endFadePress(false));
    requestAnimationFrame(tick);
  });
}());
