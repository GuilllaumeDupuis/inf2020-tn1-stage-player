"""Module 1 : Ingestion du showlist (.csv) et appariement des fichiers MP3."""

import csv
import os


def parser_duree(texte):
    """Convertit HH:MM:SS ou MM:SS en secondes, ou None si la cellule est vide."""
    chaine = texte.strip()
    if not chaine:
        return None
    parts = chaine.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(chaine)


def _lire_csv_et_mp3(dossier):
    """Lit le premier .csv (UTF-8 ou Windows-1252) et indexe les .mp3 par 2 chiffres."""
    fichiers = sorted(os.listdir(dossier))
    csvs = [f for f in fichiers if f.lower().endswith(".csv")]
    if not csvs:
        raise FileNotFoundError("Aucun fichier .csv trouve dans " + dossier)
    if len(csvs) > 1:
        raise ValueError("Plusieurs fichiers .csv trouvés : 1 seul showlist par dossier.")
    contenu = ""
    for encodage in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with open(os.path.join(dossier, csvs[0]), "r", encoding=encodage, newline="") as f:
                contenu = f.read()
            break
        except UnicodeDecodeError:
            continue
    brut = contenu.splitlines()
    entete = brut[0] if brut else ""
    sep = ";" if entete.count(";") >= entete.count(",") else ","
    lignes = []
    for rangee in csv.reader(brut, delimiter=sep):
        propre = [c.strip() for c in rangee]
        if any(propre):
            lignes.append(propre)
    index_mp3 = {}
    for nom in fichiers:
        chemin = os.path.join(dossier, nom)
        if os.path.isfile(chemin) and nom.lower().endswith(".mp3"):
            if len(nom) >= 2 and nom[:2].isdigit():
                cle = nom[:2]
                if cle not in index_mp3:
                    index_mp3[cle] = []
                index_mp3[cle].append(chemin)
    return csvs[0], lignes, index_mp3


def charger_showlist(dossier):
    """Charge le showlist du dossier et apparie chaque numero a son fichier MP3."""
    nom_csv, lignes, index_mp3 = _lire_csv_et_mp3(dossier)
    infos = {"title": os.path.basename(os.path.abspath(dossier)), "date": "", "venue": ""}
    champs = {"nom du spectacle": "title", "date du spectacle": "date",
              "lieu du spectacle": "venue"}
    cues, debut, derniere_artiste = [], 0, ""
    for pos, lig in enumerate(lignes):
        cle = lig[0].lower() if lig else ""
        if cle in champs and len(lig) > 1 and lig[1]:
            infos[champs[cle]] = lig[1]
        elif cle == "#" or "artiste" in [c.lower() for c in lig]:
            debut = pos + 1
            break
    for lig in lignes[debut:]:
        cols = lig + [""] * (4 - len(lig))
        seq_brut, artiste, chanson, duree_txt = cols[0], cols[1], cols[2], cols[3]
        if not (seq_brut or artiste or chanson):
            continue
        duree_s, haut = parser_duree(duree_txt), artiste.upper()
        if "**ANIMATION**" in haut or "**ENTRACTE**" in haut:
            kind = "entracte" if "ENTRACTE" in haut else "animation"
            cues.append({"seq": "—", "kind": kind, "artist": artiste,
                         "title": chanson or derniere_artiste, "duration_s": duree_s,
                         "mp3_path": None, "filename": "", "status": "NO_AUDIO", "alert": ""})
            continue
        seq = seq_brut.zfill(2) if seq_brut.isdigit() else seq_brut
        if artiste and "**INTRO**" not in haut:
            derniere_artiste = artiste
        matches = index_mp3.get(seq, [])
        if len(matches) == 1:
            st, al, path, nom = "OK", "", matches[0], os.path.basename(matches[0])
        elif not matches:
            st, al, path, nom = "MISSING", "MP3 MANQUANT", None, ""
        else:
            st, al, path, nom = "DUPLICATE", "DOUBLON " + seq, None, ""
        cues.append({"seq": seq, "kind": "audio", "artist": artiste, "title": chanson,
                     "duration_s": duree_s, "mp3_path": path, "filename": nom,
                     "status": st, "alert": al})
    return {"title": infos["title"], "date": infos["date"], "venue": infos["venue"],
            "csv_name": nom_csv, "cues": cues}
