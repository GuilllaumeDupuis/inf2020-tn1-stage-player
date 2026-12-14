"""Module 2 : Audio (pygame.mixer) et interface 2D haute visibilite."""

import os
import sys
import time
import pygame
import m1_showlist as m1
import m3_scheduler as m3

END_EVENT = pygame.USEREVENT + 1
C = {"fond": (11, 15, 23), "carte": (21, 28, 40), "bord": (46, 58, 78),
     "txt": (248, 250, 252), "muted": (148, 163, 184), "cyan": (34, 211, 238),
     "rouge": (239, 68, 68), "ambre": (245, 158, 11), "bleu": (14, 165, 233)}
ZONES = [
    ("PREC", pygame.Rect(42, 294, 108, 112), (30, 41, 59), (71, 85, 105), "PRÉC."),
    ("PLAY", pygame.Rect(178, 280, 140, 140), (16, 185, 129), (110, 231, 183), "PLAY"),
    ("PAUSE", pygame.Rect(346, 294, 108, 112), (30, 41, 59), (71, 85, 105), "PAUSE"),
    ("STOP", pygame.Rect(42, 434, 182, 106), (104, 27, 30), (239, 68, 68), "STOP"),
    ("SUIVANT", pygame.Rect(244, 434, 210, 106), (18, 45, 74), (56, 189, 248), "SUIVANT"),
    ("FADE", pygame.Rect(42, 558, 182, 120), (59, 30, 102), (168, 85, 247), "FADE-OUT"),
    ("DOSSIER", pygame.Rect(862, 272, 112, 34), (30, 41, 59), (71, 85, 105), "DOSSIER"),
    ("RAFRAICHIR", pygame.Rect(982, 272, 128, 34), (18, 45, 74), (56, 189, 248), "RAFRAÎCHIR"),
    ("AUTO_2S", pygame.Rect(256, 598, 62, 62), (30, 41, 59), (56, 189, 248), "AUTO 2s"),
    ("AUTO_0S", pygame.Rect(322, 598, 62, 62), (30, 41, 59), (56, 189, 248), "AUTO 0s"),
    ("MANUEL", pygame.Rect(388, 598, 62, 62), (30, 41, 59), (56, 189, 248), "MANUEL")]


def executer_commandes_audio(etat):
    """Applique les commandes audio de M3 sur pygame.mixer.music sans bloquer."""
    for cmd in etat["commandes"]:
        op = cmd[0]
        if op == "PLAY":
            cue = etat["cues"][cmd[1]]
            try:
                if cue["duration_s"] is None:
                    cue["duration_s"] = pygame.mixer.Sound(cue["mp3_path"]).get_length()
                pygame.mixer.music.load(cue["mp3_path"])
                pygame.mixer.music.set_volume(1.0)
                pygame.event.clear(END_EVENT)
                pygame.mixer.music.set_endevent(END_EVENT)
                pygame.mixer.music.play()
            except pygame.error as err:
                etat.update({"statut": "WAIT_PLAY", "alerte_ui": f"Erreur audio : {err}"})
        elif op == "PAUSE":
            pygame.mixer.music.pause()
        elif op == "UNPAUSE":
            pygame.mixer.music.unpause()
        elif op == "STOP":
            pygame.mixer.music.set_endevent(0)
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
            pygame.event.clear(END_EVENT)
        elif op == "VOL":
            pygame.mixer.music.set_volume(cmd[1])
    etat["commandes"].clear()


def _dessiner_icone(ecran, nom, cx, cy):
    """Dessine les icones vectorielles 2D des boutons (pygame.draw)."""
    polys = {
        "PREC": [[(cx + 12, cy - 11), (cx + 12, cy + 11), (cx - 6, cy)]],
        "PLAY": [[(cx - 14, cy - 22), (cx - 14, cy + 22), (cx + 22, cy)]],
        "SUIVANT": [[(cx - 16, cy - 11), (cx - 16, cy + 11), (cx, cy)],
                    [(cx + 1, cy - 11), (cx + 1, cy + 11), (cx + 17, cy)]],
    }
    for pts in polys.get(nom, []):
        pygame.draw.polygon(ecran, C["txt"], pts)
    if nom == "PREC":
        pygame.draw.rect(ecran, C["txt"], (cx - 12, cy - 11, 4, 22))
    elif nom == "PAUSE":
        for dx in (-10, 3):
            pygame.draw.rect(ecran, C["txt"], (cx + dx, cy - 11, 7, 22), border_radius=2)
    elif nom == "STOP":
        pygame.draw.rect(ecran, (248, 113, 113), (cx - 12, cy - 12, 24, 24), border_radius=4)
    elif nom == "FADE":
        spk = [(cx - 28, cy - 4), (cx - 22, cy - 4), (cx - 13, cy - 11),
               (cx - 13, cy + 11), (cx - 22, cy + 4), (cx - 28, cy + 4)]
        pygame.draw.polygon(ecran, C["txt"], spk)
        for i, h in enumerate((22, 17, 13, 8, 4)):
            pygame.draw.rect(ecran, C["txt"], (cx - 6 + i * 7, cy + 11 - h, 4, h), border_radius=2)
    elif nom == "DOSSIER":
        pygame.draw.rect(ecran, C["txt"], (cx - 8, cy - 6, 7, 3), border_radius=1)
        pygame.draw.rect(ecran, C["txt"], (cx - 8, cy - 4, 16, 11), 2, border_radius=2)
    elif nom == "RAFRAICHIR":
        pygame.draw.arc(ecran, C["txt"], (cx - 7, cy - 7, 14, 14), 0.7, 5.5, 2)
        pygame.draw.polygon(ecran, C["txt"], [(cx + 2, cy - 8), (cx + 7, cy - 7), (cx + 5, cy - 2)])


def dessiner_ecran(ecran, show, etat, pol, scroll, t):
    """Rend l'interface coulisse conforme a schema_stage_player_v2."""
    ecran.fill(C["fond"])
    cues, idx, ch = etat["cues"], etat["index"], m3.calculer_chronos(etat)
    cue = cues[idx] if cues else {"seq": "--", "kind": "audio", "artist": "", "title": "Aucun show",
                                  "filename": "", "alert": ""}
    titre_act = (f"{cue['artist']} — {cue['title']}" if cue.get("kind") != "audio" and cue["title"]
                 else (cue["title"] or cue["artist"]))
    c_rest = C["rouge"] if ch["niveau"] == "red" else (C["ambre"] if ch["alerte_15s"] else C["txt"])
    info = cue["alert"] or etat["alerte_ui"] or (
        "Segment sans audio • attente PLAY en fin" if cue.get("kind") != "audio"
        else (f"{cue['artist']} — {cue['filename']}" if cue["filename"] else cue["artist"]))
    wr = ch["warn_ratio"]
    warn_x = 40 + int(1070 * (1.0 - wr)) if wr > 0 else 1110
    rects = [((20, 18, 1110, 134), C["carte"], C["bord"]), ((20, 166, 1110, 56), C["carte"], C["bord"]),
             ((20, 238, 456, 464), C["carte"], C["bord"]), ((492, 238, 638, 464), C["carte"], C["bord"]),
             ((770, 32, 340, 106), (15, 22, 34), C["bord"]), ((244, 558, 210, 120), (17, 24, 39), C["bleu"]),
             ((40, 186, 1070, 16), (30, 41, 59), None)]
    if wr > 0:
        rects.append(((warn_x, 186, max(4, 1110 - warn_x), 16), (120, 82, 20), None))
    c_bar = C["rouge"] if ch["niveau"] == "red" else (C["ambre"] if ch["alerte_15s"] else C["cyan"])
    if ch["ratio"] > 0:
        rects.append(((40, 186, max(12, int(1070 * ch["ratio"])), 16), c_bar, None))
    for r, bg, bd in rects:
        pygame.draw.rect(ecran, bg, r, border_radius=10)
        if bd:
            pygame.draw.rect(ecran, bd, r, 1, border_radius=10)
    if wr > 0:
        pygame.draw.line(ecran, C["ambre"], (warn_x, 182), (warn_x, 205), 2)
    playhead_x = 40 + int(1070 * ch["ratio"])
    pygame.draw.line(ecran, C["rouge"], (playhead_x, 180), (playhead_x, 208), 3)
    c_info = C["rouge"] if (cue["alert"] or etat["alerte_ui"]) else C["muted"]
    sl_tit = f"SHOW LIST ({scroll + 1}–{min(len(cues), scroll + 6)} / {len(cues)})" if len(cues) > 6 else "SHOW LIST"
    textes = [
        ("sm", f"DRAG SHOW — {show['title']}", C["muted"], (40, 32)),
        ("xl", f"{cue['seq']} • {titre_act}"[:42], C["txt"], (40, 62)),
        ("mono", info[:82], c_info, (40, 106)), ("xs", "ÉCOULÉ", C["muted"], (790, 44)),
        ("xs", "RESTANT", C["ambre"], (960, 44)), ("ch", ch["ecoule_str"], C["txt"], (790, 72)),
        ("ch", ch["restant_str"], c_rest, (955, 72)), ("md", sl_tit, C["txt"], (512, 274)),
        ("xs", "ENCHAÎNEMENT", C["muted"], (298, 569))]
    if wr > 0:
        textes.append(("xs", "-0:15", C["ambre"], (min(1072, max(40, warn_x - 16)), 204)))
    for p, txt, coul, pos in textes:
        ecran.blit(pol[p].render(txt, True, coul), pos)
    for nom, r, bg, bd, lib in ZONES:
        flash = nom == "PLAY" and ch["clignote"] and int(t * 2) % 2 == 1
        fond = C["ambre"] if flash else ((2, 132, 199) if etat["mode"] == nom else bg)
        if nom == "PLAY":
            pygame.draw.circle(ecran, fond, r.center, 70)
            pygame.draw.circle(ecran, bd, r.center, 70, 3)
            _dessiner_icone(ecran, nom, r.centerx, r.centery - 12)
            s = pol["md"].render(lib, True, C["txt"])
            ecran.blit(s, s.get_rect(center=(r.centerx, r.centery + 32)))
        else:
            pygame.draw.rect(ecran, fond, r, border_radius=10)
            pygame.draw.rect(ecran, bd, r, 2, border_radius=10)
            if nom == "DOSSIER":
                _dessiner_icone(ecran, nom, r.x + 17, r.centery)
                s = pol["xs"].render(lib, True, C["txt"])
                ecran.blit(s, s.get_rect(center=(r.x + 68, r.centery)))
            elif nom == "RAFRAICHIR":
                _dessiner_icone(ecran, nom, r.x + 17, r.centery)
                s = pol["xs"].render(lib, True, C["txt"])
                ecran.blit(s, s.get_rect(center=(r.x + 76, r.centery)))
            elif "AUTO" in nom or nom == "MANUEL":
                s = pol["xs"].render(lib, True, C["txt"])
                ecran.blit(s, s.get_rect(center=r.center))
            elif nom == "FADE":
                _dessiner_icone(ecran, nom, r.centerx, r.centery - 26)
                s = pol["md"].render(lib, True, C["txt"])
                ecran.blit(s, s.get_rect(center=(r.centerx, r.centery + 4)))
                sub = "CONFIRMER ?" if etat["fade_arme"] > t else "3 s • appui long"
                ss = pol["xs"].render(sub, True, C["ambre"] if etat["fade_arme"] > t else C["muted"])
                ecran.blit(ss, ss.get_rect(center=(r.centerx, r.centery + 30)))
            else:
                _dessiner_icone(ecran, nom, r.centerx, r.centery - 15)
                s = pol["md"].render(lib, True, C["txt"])
                ecran.blit(s, s.get_rect(center=(r.centerx, r.centery + 20)))
    for k in range(scroll, min(len(cues), scroll + 6)):
        c, ry = cues[k], 326 + (k - scroll) * 58
        bg_r = (13, 94, 67) if k == idx else ((26, 23, 51) if c["kind"] != "audio" else (16, 22, 33))
        pygame.draw.rect(ecran, bg_r, (510, ry, 588, 50), border_radius=8)
        tc = C["muted"] if k < idx else C["txt"]
        if k == idx:
            pygame.draw.polygon(ecran, C["txt"], [(522, ry + 17), (522, ry + 33), (534, ry + 25)])
        titre_r = f"{c['seq']} {c['artist']}" + (f" — {c['title']}" if c["title"] else "")
        d_txt = c["alert"] or (m3.formater_temps(c["duration_s"]) if c["duration_s"] is not None else "--:--")
        ecran.blit(pol["sm"].render(titre_r[:42], True, tc), (542 if k == idx else 522, ry + 8))
        ecran.blit(pol["mono"].render(d_txt, True, C["rouge"] if c["alert"] else tc), (973, ry + 14))
    if len(cues) > 6:
        pygame.draw.rect(ecran, (30, 41, 59), (1106, 326, 8, 340), border_radius=4)
        th = max(36, int(340 * 6 / len(cues)))
        ty = 326 + int((340 - th) * scroll / (len(cues) - 6))
        pygame.draw.rect(ecran, (100, 116, 139), (1106, ty, 8, th), border_radius=4)
    if pygame.Rect(244, 558, 210, 120).collidepoint(pygame.mouse.get_pos()):
        tip_r = pygame.Rect(244, 532, 210, 22)
        pygame.draw.rect(ecran, (15, 23, 42), tip_r, border_radius=6)
        pygame.draw.rect(ecran, C["bleu"], tip_r, 1, border_radius=6)
        ts = pol["xs"].render("Fin d'animation : attente PLAY", True, C["txt"])
        ecran.blit(ts, ts.get_rect(center=tip_r.center))
    pygame.display.flip()


def _choisir_dossier(depart):
    """Ouvre le selecteur natif de dossier sans imposer Tk aux tests headless."""
    import tkinter as tk
    from tkinter import filedialog
    racine = tk.Tk()
    racine.withdraw()
    racine.attributes("-topmost", True)
    choix = filedialog.askdirectory(initialdir=depart, title="Choisir le dossier du spectacle")
    racine.destroy()
    return choix or ""


def _charger_show(dossier):
    """Charge un showlist et remonte une alerte UI si le dossier est invalide."""
    try:
        sh = m1.charger_showlist(dossier)
        return sh, m3.creer_etat(sh["cues"])
    except (FileNotFoundError, ValueError) as err:
        sh = {"title": os.path.basename(os.path.abspath(dossier)), "date": "", "venue": "", "cues": []}
        et = m3.creer_etat([])
        et["alerte_ui"] = str(err)
        return sh, et


def lancer_interface(dossier=None):
    """Boucle principale Pygame : evenements utilisateur, audio et 30 FPS."""
    src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
    if not dossier:
        dossier = _choisir_dossier(src_dir)
        if not dossier:
            return
    pygame.init()
    pygame.mixer.init(44100, -16, 2, 1024)
    pygame.mixer.music.set_endevent(END_EVENT)
    ecran = pygame.display.set_mode((1150, 720))
    pygame.display.set_caption("Showtime! Stage Player — Python")
    pol = {k: pygame.font.SysFont(f, sz, True) for k, f, sz in [
        ("xs", "Segoe UI", 13), ("sm", "Segoe UI", 16), ("md", "Segoe UI", 18),
        ("xl", "Segoe UI", 26), ("ch", "Consolas", 36), ("mono", "Consolas", 14)]}
    show, etat = _charger_show(dossier)
    horloge, scroll, appui_fade, actif, prev_idx = pygame.time.Clock(), 0, 0.0, True, 0
    while actif:
        t, fini = time.monotonic(), False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                actif = False
            elif ev.type == END_EVENT and etat["statut"] in ("PLAYING", "FADING"):
                fini = True
            elif ev.type == pygame.MOUSEWHEEL:
                scroll = max(0, min(max(0, len(etat["cues"]) - 6), scroll - ev.y))
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for nom, r, *_ in ZONES:
                    if r.collidepoint(ev.pos):
                        if nom == "FADE":
                            appui_fade = t
                        elif nom == "DOSSIER":
                            choix = _choisir_dossier(os.path.dirname(os.path.abspath(dossier)))
                            if choix:
                                pygame.mixer.music.set_endevent(0)
                                pygame.mixer.music.stop()
                                pygame.mixer.music.unload()
                                dossier, scroll, prev_idx = choix, 0, 0
                                show, etat = _charger_show(dossier)
                        elif nom == "RAFRAICHIR":
                            try:
                                show = m1.charger_showlist(dossier)
                                m3.commander(etat, "RAFRAICHIR", show["cues"], t)
                            except (FileNotFoundError, ValueError) as err:
                                etat["alerte_ui"] = str(err)
                        else:
                            act = "MODE" if nom in ("AUTO_2S", "AUTO_0S", "MANUEL") else nom
                            m3.commander(etat, act, nom, t)
                for k in range(scroll, min(len(etat["cues"]), scroll + 6)):
                    if pygame.Rect(510, 326 + (k - scroll) * 58, 588, 50).collidepoint(ev.pos):
                        m3.commander(etat, "SELECT", k, t)
                if len(etat["cues"]) > 6 and pygame.Rect(1102, 326, 16, 340).collidepoint(ev.pos):
                    scroll = round((ev.pos[1] - 326) / 340 * (len(etat["cues"]) - 6))
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and appui_fade > 0.0:
                if (t - appui_fade) < m3.APPUI_LONG_S:
                    m3.commander(etat, "FADE_CLIC", None, t)
                appui_fade = 0.0
        if appui_fade > 0.0 and (t - appui_fade) >= m3.APPUI_LONG_S:
            m3.commander(etat, "FADE_LONG", None, t)
            appui_fade = 0.0
        m3.mettre_a_jour(etat, t, fini)
        if etat["index"] != prev_idx:
            prev_idx = etat["index"]
            scroll = min(max(scroll, prev_idx - 5), prev_idx)
        scroll = max(0, min(scroll, len(etat["cues"]) - 6))
        executer_commandes_audio(etat)
        dessiner_ecran(ecran, show, etat, pol, scroll, t)
        horloge.tick(30)
    pygame.quit()


if __name__ == "__main__":
    lancer_interface(sys.argv[1] if len(sys.argv) > 1 else None)
