/* Module 3 : Machine d'etats et chronometres temps reel (horloge monotone). */
(function (globalScope) {
  const FADE_DUREE = 3.0, GAP_AUTO_2S = 2.0, ALERTE_FIN_S = 15.0, APPUI_LONG_S = 0.7;
  const nowSec = (m) => (m == null ? performance.now() / 1000 : m);

  function creerEtat(cues) {
    return {
      cues: cues || [], index: 0, statut: "STOPPED", mode: "AUTO_2S",
      ecoule: 0.0, depassement: 0.0, ancre: 0.0, debut_fade: 0.0,
      vol_fade: 1.0, volume: 1.0, fade_arme: 0.0, fin_attente: 0.0,
      alerte_ui: "", commandes: []
    };
  }

  function formaterTemps(secondes, prefixe = "") {
    const total = Math.floor(Math.max(0.0, secondes));
    const mm = String(Math.floor(total / 60)).padStart(2, "0");
    const ss = String(total % 60).padStart(2, "0");
    return `${prefixe}${mm}:${ss}`;
  }

  function demarrer(etat, t, lancer = true, statutArret = "STOPPED") {
    const cue = etat.cues[etat.index];
    etat.commandes.push(["STOP"], ["VOL", 1.0]);
    Object.assign(etat, { ecoule: 0.0, depassement: 0.0, volume: 1.0, fade_arme: 0.0, alerte_ui: "" });
    if (!lancer) etat.statut = statutArret;
    else if (cue.kind === "audio" && !cue.mp3_path) {
      etat.statut = "WAIT_PLAY";
      etat.alerte_ui = cue.alert || "MP3 MANQUANT";
    } else {
      etat.statut = "PLAYING";
      etat.ancre = t;
      if (cue.kind === "audio") etat.commandes.push(["PLAY", etat.index]);
    }
  }

  function commander(etat, action, valeur = null, maintenant = null) {
    const t = nowSec(maintenant), cues = etat.cues, st = etat.statut;
    if (action === "MODE" && ["AUTO_2S", "AUTO_0S", "MANUEL"].includes(valeur)) etat.mode = valeur;
    else if (action === "RAFRAICHIR") {
      etat.cues = valeur || [];
      etat.index = etat.cues.length ? Math.min(etat.index, etat.cues.length - 1) : 0;
      if (!etat.cues.length || ["OK", "NO_AUDIO"].includes(etat.cues[etat.index].status)) etat.alerte_ui = "";
    } else if (action === "STOP") demarrer(etat, t, false);
    else if (action === "PAUSE" && (st === "PLAYING" || st === "FADING")) {
      etat.ecoule = Math.max(0.0, t - etat.ancre);
      Object.assign(etat, { statut: "PAUSED", fade_arme: 0.0, volume: 1.0 });
      if (cues[etat.index].kind === "audio") etat.commandes.push(["PAUSE"], ["VOL", 1.0]);
    } else if (action === "PLAY" && cues.length && st !== "PLAYING" && st !== "FADING") {
      if (st === "PAUSED") {
        Object.assign(etat, { statut: "PLAYING", ancre: t - etat.ecoule });
        if (cues[etat.index].kind === "audio") etat.commandes.push(["UNPAUSE"]);
      } else if (st === "OVERTIME" && etat.index + 1 >= cues.length) etat.statut = "FINISHED";
      else {
        if (st === "OVERTIME") etat.index += 1;
        demarrer(etat, t, true);
      }
    } else if ((action === "PREC" || action === "SUIVANT" || action === "SELECT") && cues.length) {
      const cible = action === "SELECT" ? valeur : etat.index + (action === "PREC" ? -1 : 1);
      if (cible >= 0 && cible < cues.length) {
        etat.index = cible;
        const lancer = st === "PLAYING" || st === "FADING" || cues[cible].kind !== "audio";
        const arret = (st === "WAIT_PLAY" || etat.mode === "MANUEL") ? "WAIT_PLAY" : "STOPPED";
        demarrer(etat, t, lancer, arret);
      }
    } else if ((action === "FADE_CLIC" || action === "FADE_LONG") && st === "PLAYING") {
      if (action === "FADE_LONG" || t <= etat.fade_arme) {
        Object.assign(etat, { fade_arme: 0.0, statut: "FADING", debut_fade: t, vol_fade: etat.volume });
      } else etat.fade_arme = t + 3.0;
    }
  }

  function mettreAJour(etat, maintenant = null, audioFini = false) {
    const t = nowSec(maintenant), st = etat.statut;
    if (etat.fade_arme && t > etat.fade_arme) etat.fade_arme = 0.0;
    if (st === "GAP_WAIT" && t >= etat.fin_attente) {
      etat.index += 1;
      demarrer(etat, t, true);
      return;
    }
    if (st === "OVERTIME") etat.depassement = Math.max(0.0, t - etat.ancre);
    if (st !== "PLAYING" && st !== "FADING") return;
    const cue = etat.cues[etat.index];
    etat.ecoule = Math.max(0.0, t - etat.ancre);
    let fini = audioFini || (cue.kind !== "audio" && cue.duration_s != null && etat.ecoule >= cue.duration_s);
    if (st === "FADING") {
      const p = Math.min(1.0, (t - etat.debut_fade) / FADE_DUREE);
      etat.volume = Math.max(0.0, etat.vol_fade * (1.0 - p));
      etat.commandes.push(["VOL", etat.volume]);
      if (p >= 1.0) fini = true;
    }
    if (!fini) return;
    Object.assign(etat, { volume: 1.0, fade_arme: 0.0 });
    if (cue.kind !== "audio") {
      Object.assign(etat, { statut: "OVERTIME", depassement: 0.0, ancre: t });
      return;
    }
    etat.commandes.push(["STOP"], ["VOL", 1.0]);
    if (etat.index + 1 >= etat.cues.length) etat.statut = "FINISHED";
    else if (etat.mode === "AUTO_2S") Object.assign(etat, { statut: "GAP_WAIT", fin_attente: t + GAP_AUTO_2S });
    else if (etat.mode === "AUTO_0S") { etat.index += 1; demarrer(etat, t, true); }
    else {
      etat.index += 1;
      if (etat.cues[etat.index].kind !== "audio") demarrer(etat, t, true);
      else Object.assign(etat, { ecoule: 0.0, statut: "WAIT_PLAY" });
    }
  }

  function calculerChronos(etat) {
    const d = etat.cues.length ? etat.cues[etat.index].duration_s : null;
    const warn_ratio = (d != null && d > 0.0) ? Math.min(1.0, ALERTE_FIN_S / d) : 0.0;
    if (etat.statut === "OVERTIME") {
      return {
        ecoule_str: formaterTemps(d || etat.ecoule),
        restant_str: formaterTemps(etat.depassement, "+"),
        ratio: 1.0, warn_ratio, alerte_15s: true,
        niveau: etat.depassement > ALERTE_FIN_S ? "red" : "amber", clignote: true
      };
    }
    const restant = d != null ? Math.max(0.0, d - etat.ecoule) : 0.0;
    const ratio = (d != null && d > 0.0) ? Math.min(1.0, etat.ecoule / d) : 0.0;
    return {
      ecoule_str: formaterTemps(etat.ecoule),
      restant_str: d != null ? formaterTemps(restant, "-") : "--:--",
      ratio, warn_ratio, alerte_15s: d != null && restant > 0.0 && restant <= ALERTE_FIN_S,
      niveau: "", clignote: etat.statut === "WAIT_PLAY" || etat.statut === "OVERTIME"
    };
  }

  const api = { FADE_DUREE, GAP_AUTO_2S, ALERTE_FIN_S, APPUI_LONG_S, creerEtat, formaterTemps, commander, mettreAJour, calculerChronos };
  if (typeof module !== "undefined") module.exports = api;
  else globalScope.M3Scheduler = api;
}(typeof window !== "undefined" ? window : globalThis));
