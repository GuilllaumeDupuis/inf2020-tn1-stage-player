"""Module 3 : Machine d'etats et chronometres temps reel (horloge monotone)."""

import time

FADE_DUREE, GAP_AUTO_2S, ALERTE_FIN_S, APPUI_LONG_S = 3.0, 2.0, 15.0, 0.7


def creer_etat(cues):
    """Initialise le dictionnaire d'etat du lecteur pour un showlist."""
    return {"cues": cues, "index": 0, "statut": "STOPPED", "mode": "AUTO_2S",
            "ecoule": 0.0, "depassement": 0.0, "ancre": 0.0, "debut_fade": 0.0,
            "vol_fade": 1.0, "volume": 1.0, "fade_arme": 0.0, "fin_attente": 0.0,
            "alerte_ui": "", "commandes": []}


def formater_temps(secondes, prefixe=""):
    """Formate une duree en MM:SS (ex. 10:19 ou -02:58) sans troncature."""
    total = int(max(0.0, secondes))
    return f"{prefixe}{total // 60:02d}:{total % 60:02d}"


def _demarrer(etat, t, lancer=True, statut_arret="STOPPED"):
    """Coupe l'audio precedent, reinitialise les compteurs et demarre si lancer=True."""
    cue = etat["cues"][etat["index"]]
    etat["commandes"].extend([("STOP",), ("VOL", 1.0)])
    etat.update({"ecoule": 0.0, "depassement": 0.0, "volume": 1.0,
                 "fade_arme": 0.0, "alerte_ui": ""})
    if not lancer:
        etat["statut"] = statut_arret
    elif cue["kind"] == "audio" and not cue["mp3_path"]:
        etat["statut"] = "WAIT_PLAY"
        etat["alerte_ui"] = cue["alert"] or "MP3 MANQUANT"
    else:
        etat.update({"statut": "PLAYING", "ancre": t})
        if cue["kind"] == "audio":
            etat["commandes"].append(("PLAY", etat["index"]))


def commander(etat, action, valeur=None, maintenant=None):
    """Traite PLAY, PAUSE, STOP, PREC, SUIVANT, SELECT, FADE_CLIC, FADE_LONG, MODE, RAFRAICHIR."""
    t = time.monotonic() if maintenant is None else maintenant
    cues, st = etat["cues"], etat["statut"]
    if action == "MODE" and valeur in ("AUTO_2S", "AUTO_0S", "MANUEL"):
        etat["mode"] = valeur
    elif action == "RAFRAICHIR":
        etat["cues"] = valeur
        etat["index"] = min(etat["index"], len(valeur) - 1) if valeur else 0
        if not valeur or valeur[etat["index"]]["status"] in ("OK", "NO_AUDIO"):
            etat["alerte_ui"] = ""
    elif action == "STOP":
        _demarrer(etat, t, False)
    elif action == "PAUSE" and st in ("PLAYING", "FADING"):
        etat["ecoule"] = max(0.0, t - etat["ancre"])
        etat.update({"statut": "PAUSED", "fade_arme": 0.0, "volume": 1.0})
        if cues[etat["index"]]["kind"] == "audio":
            etat["commandes"].extend([("PAUSE",), ("VOL", 1.0)])
    elif action == "PLAY" and cues and st not in ("PLAYING", "FADING"):
        if st == "PAUSED":
            etat.update({"statut": "PLAYING", "ancre": t - etat["ecoule"]})
            if cues[etat["index"]]["kind"] == "audio":
                etat["commandes"].append(("UNPAUSE",))
        elif st == "OVERTIME" and etat["index"] + 1 >= len(cues):
            etat["statut"] = "FINISHED"
        else:
            if st == "OVERTIME":
                etat["index"] += 1
            _demarrer(etat, t)
    elif action in ("PREC", "SUIVANT", "SELECT") and cues:
        cible = valeur if action == "SELECT" else etat["index"] + (-1 if action == "PREC" else 1)
        if 0 <= cible < len(cues):
            etat["index"] = cible
            lancer = st in ("PLAYING", "FADING") or cues[cible]["kind"] != "audio"
            arret = "WAIT_PLAY" if (st == "WAIT_PLAY" or etat["mode"] == "MANUEL") else "STOPPED"
            _demarrer(etat, t, lancer, arret)
    elif action in ("FADE_CLIC", "FADE_LONG") and st == "PLAYING":
        if action == "FADE_LONG" or t <= etat["fade_arme"]:
            etat.update({"fade_arme": 0.0, "statut": "FADING",
                         "debut_fade": t, "vol_fade": etat["volume"]})
        else:
            etat["fade_arme"] = t + 3.0


def mettre_a_jour(etat, maintenant=None, audio_fini=False):
    """Met a jour chronos monotones, fondu 3 s, pause 2 s et depassement."""
    t = time.monotonic() if maintenant is None else maintenant
    if etat["fade_arme"] and t > etat["fade_arme"]:
        etat["fade_arme"] = 0.0
    st = etat["statut"]
    if st == "GAP_WAIT" and t >= etat["fin_attente"]:
        etat["index"] += 1
        _demarrer(etat, t)
        return
    if st == "OVERTIME":
        etat["depassement"] = max(0.0, t - etat["ancre"])
    if st not in ("PLAYING", "FADING"):
        return
    cue = etat["cues"][etat["index"]]
    etat["ecoule"] = max(0.0, t - etat["ancre"])
    duree = cue["duration_s"]
    fini = audio_fini or (cue["kind"] != "audio" and duree is not None and etat["ecoule"] >= duree)
    if st == "FADING":
        progres = min(1.0, (t - etat["debut_fade"]) / FADE_DUREE)
        etat["volume"] = max(0.0, etat["vol_fade"] * (1.0 - progres))
        etat["commandes"].append(("VOL", etat["volume"]))
        fini = fini or progres >= 1.0
    if not fini:
        return
    etat.update({"volume": 1.0, "fade_arme": 0.0})
    if cue["kind"] != "audio":
        etat.update({"statut": "OVERTIME", "depassement": 0.0, "ancre": t})
        return
    etat["commandes"].extend([("STOP",), ("VOL", 1.0)])
    if etat["index"] + 1 >= len(etat["cues"]):
        etat["statut"] = "FINISHED"
    elif etat["mode"] == "AUTO_2S":
        etat.update({"statut": "GAP_WAIT", "fin_attente": t + GAP_AUTO_2S})
    elif etat["mode"] == "AUTO_0S":
        etat["index"] += 1
        _demarrer(etat, t)
    else:
        etat["index"] += 1
        if etat["cues"][etat["index"]]["kind"] != "audio":
            _demarrer(etat, t, True)
        else:
            etat.update({"ecoule": 0.0, "statut": "WAIT_PLAY"})


def calculer_chronos(etat):
    """Retourne les chaines MM:SS, le ratio de barre et les alertes visuelles."""
    d = etat["cues"][etat["index"]]["duration_s"] if etat["cues"] else None
    warn_ratio = min(1.0, ALERTE_FIN_S / d) if (d is not None and d > 0.0) else 0.0
    if etat["statut"] == "OVERTIME":
        niv = "red" if etat["depassement"] > ALERTE_FIN_S else "amber"
        return {"ecoule_str": formater_temps(d or etat["ecoule"]),
                "restant_str": formater_temps(etat["depassement"], "+"),
                "ratio": 1.0, "warn_ratio": warn_ratio, "alerte_15s": True,
                "niveau": niv, "clignote": True}
    restant = max(0.0, d - etat["ecoule"]) if d is not None else 0.0
    ratio = min(1.0, etat["ecoule"] / d) if (d is not None and d > 0.0) else 0.0
    return {"ecoule_str": formater_temps(etat["ecoule"]),
            "restant_str": formater_temps(restant, "-") if d is not None else "--:--",
            "ratio": ratio, "warn_ratio": warn_ratio,
            "alerte_15s": (d is not None and 0.0 < restant <= ALERTE_FIN_S),
            "niveau": "", "clignote": etat["statut"] in ("WAIT_PLAY", "OVERTIME")}
