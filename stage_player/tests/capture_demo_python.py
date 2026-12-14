"""Automatisation des captures PNG et video MP4 (pygame-ce + ffmpeg) pour TN1."""

import os
import shutil
import subprocess
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PYTHON_DIR = os.path.join(ROOT, "python")
MERCREDI_DIR = os.path.abspath(os.path.join(ROOT, "..", "src", "Mercredi"))
OUT_DIR = os.path.join(os.path.dirname(__file__), "captures")
sys.path.insert(0, PYTHON_DIR)

import pygame
import m1_showlist as m1
import m2_stage_ui as m2
import m3_scheduler as m3


def init_fonts():
    return {k: pygame.font.SysFont(f, sz, True) for k, f, sz in [
        ("xs", "Segoe UI", 13), ("sm", "Segoe UI", 16), ("md", "Segoe UI", 18),
        ("xl", "Segoe UI", 26), ("ch", "Consolas", 36), ("mono", "Consolas", 14)]}


def dessiner_curseur(ecran, x, y, clic=False):
    if clic:
        pygame.draw.circle(ecran, (34, 211, 238), (int(x), int(y)), 18, 3)
    pts = [(x, y), (x, y + 20), (x + 6, y + 15), (x + 11, y + 24),
           (x + 14, y + 22), (x + 9, y + 13), (x + 16, y + 13)]
    pygame.draw.polygon(ecran, (248, 250, 252), pts)
    pygame.draw.polygon(ecran, (15, 23, 42), pts, 2)


def generer_captures_statiques(ecran, pol, show):
    # 1. Lecture normale 02 Miami sound machine a 02:14 (equivalent schema_stage_player_v2)
    etat = m3.creer_etat([dict(c) for c in show["cues"]])
    m3.commander(etat, "SELECT", 3, 0.0)
    m3.commander(etat, "PLAY", None, 0.0)
    m3.mettre_a_jour(etat, 134.0)
    m2.dessiner_ecran(ecran, show, etat, pol, 0, 134.0)
    pygame.image.save(ecran, os.path.join(OUT_DIR, "py_01_playback.png"))

    # 2. Animation en depassement rouge (+00:18) + bouton PLAY clignotant
    etat2 = m3.creer_etat([dict(c) for c in show["cues"]])
    m3.commander(etat2, "SELECT", 2, 0.0)
    m3.commander(etat2, "PLAY", None, 0.0)
    m3.mettre_a_jour(etat2, 240.0)
    m3.mettre_a_jour(etat2, 258.6)
    m2.dessiner_ecran(ecran, show, etat2, pol, 0, 258.6)
    pygame.image.save(ecran, os.path.join(OUT_DIR, "py_02_overtime_alert.png"))

    # 3. Zone -0:15 active (-00:11 ambre) + FADE-OUT arme (CONFIRMER ?)
    etat3 = m3.creer_etat([dict(c) for c in show["cues"]])
    m3.commander(etat3, "SELECT", 3, 0.0)
    m3.commander(etat3, "PLAY", None, 0.0)
    m3.mettre_a_jour(etat3, 301.0)
    m3.commander(etat3, "FADE_CLIC", None, 301.0)
    m2.dessiner_ecran(ecran, show, etat3, pol, 0, 301.0)
    pygame.image.save(ecran, os.path.join(OUT_DIR, "py_03_fade_warn15.png"))


def generer_video_demo(ecran, pol, show):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg introuvable dans le PATH")
    out_mp4 = os.path.join(OUT_DIR, "demo_python_stage_player.mp4")
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "1150x720",
           "-framerate", "30", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    etat = m3.creer_etat([dict(c) for c in show["cues"]])
    etat["cues"][0]["duration_s"] = pygame.mixer.Sound(etat["cues"][0]["mp3_path"]).get_length()

    t_virt, scroll, cx, cy = 0.0, 0, 248.0, 350.0
    m3.commander(etat, "SELECT", 3, t_virt)
    m3.commander(etat, "PLAY", None, t_virt)
    t_virt = 132.0
    etat["ancre"] = 0.0

    def step_frames(nb, tx, ty, dt=1.0 / 30.0, click_at=None, on_click=None):
        nonlocal t_virt, cx, cy, scroll
        sx, sy = cx, cy
        for i in range(nb):
            u = (i + 1) / nb
            cx, cy = sx + (tx - sx) * u, sy + (ty - sy) * u
            t_virt += dt
            if click_at is not None and i == click_at and on_click:
                on_click()
            m3.mettre_a_jour(etat, t_virt)
            scroll = max(0, min(max(0, len(etat["cues"]) - 6), min(max(scroll, etat["index"] - 5), etat["index"])))
            m2.dessiner_ecran(ecran, show, etat, pol, scroll, t_virt)
            dessiner_curseur(ecran, cx, cy, clic=(click_at is not None and abs(i - click_at) <= 3))
            pygame.display.flip()
            proc.stdin.write(pygame.image.tobytes(ecran, "RGB"))

    step_frames(35, 349, 487, click_at=30, on_click=lambda: m3.commander(etat, "SUIVANT", None, t_virt))
    step_frames(35, 650, 351, click_at=30, on_click=lambda: m3.commander(etat, "SELECT", 0, t_virt))
    step_frames(40, 419, 620, click_at=35, on_click=lambda: m3.commander(etat, "MODE", "MANUEL", t_virt))
    step_frames(25, 650, 409, click_at=20, on_click=lambda: m3.commander(etat, "SELECT", 1, t_virt))
    step_frames(30, 349, 487, click_at=25, on_click=lambda: m3.commander(etat, "SUIVANT", None, t_virt))
    step_frames(45, 248, 350, dt=5.7)  # Avance rapide vers overtime rouge (+00:16+)
    step_frames(30, 248, 350, click_at=10, on_click=lambda: m3.commander(etat, "PLAY", None, t_virt))
    step_frames(40, 133, 618, dt=7.45)  # Avance vers fin de piste 02 (-0:15 ambre)
    step_frames(20, 133, 618, click_at=15, on_click=lambda: m3.commander(etat, "FADE_CLIC", None, t_virt))
    step_frames(20, 133, 618, click_at=10, on_click=lambda: m3.commander(etat, "FADE_CLIC", None, t_virt))
    step_frames(60, 133, 618, dt=0.06)  # 3.6 s pour voir fade -> WAIT_PLAY clignotant

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="replace")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg rc={rc}: {err}")
    return out_mp4


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    pygame.init()
    pygame.mixer.init(44100, -16, 2, 1024)
    ecran = pygame.display.set_mode((1150, 720))
    pol = init_fonts()
    show = m1.charger_showlist(MERCREDI_DIR)
    generer_captures_statiques(ecran, pol, show)
    mp4 = generer_video_demo(ecran, pol, show)
    pygame.quit()
    print("Python captures OK:", os.listdir(OUT_DIR), "->", mp4)


if __name__ == "__main__":
    main()
