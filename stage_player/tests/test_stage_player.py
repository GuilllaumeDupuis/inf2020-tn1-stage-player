"""Suite unittest INF2020 TN1 : validation des 22 cas de tests (T1.1 -> T3.6) + benchmarks."""

import os
import shutil
import struct
import sys
import tempfile
import time
import unittest
import wave

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PYTHON_DIR = os.path.join(ROOT, "python")
MERCREDI_DIR = os.path.abspath(os.path.join(ROOT, "..", "src", "Mercredi"))
sys.path.insert(0, PYTHON_DIR)

import pygame
import m1_showlist as m1
import m2_stage_ui as m2
import m3_scheduler as m3


def creer_wav_mono(chemin, freq=22050, duree_s=0.3):
    """Genere un court fichier WAV mono pour tester les taux/canaux varies dans SDL."""
    n = int(freq * duree_s)
    with wave.open(chemin, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(freq)
        wf.writeframes(struct.pack("<" + ("h" * n), *([0] * n)))


class TestStagePlayerTN1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.mixer.init(44100, -16, 2, 1024)
        cls.show = m1.charger_showlist(MERCREDI_DIR)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_t1_1_chargement_mercredi(self):
        self.assertEqual(len(self.show["cues"]), 16)
        audios = [c for c in self.show["cues"] if c["kind"] == "audio"]
        anims = [c for c in self.show["cues"] if c["kind"] == "animation"]
        self.assertEqual(len(audios), 14)
        self.assertEqual(len(anims), 2)
        self.assertTrue(all(c["status"] == "OK" for c in audios))

    def test_t1_2_csv_fr_windows1252_lignes_vides(self):
        self.assertEqual(self.show["csv_name"], "showlist mercredi.csv")
        self.assertEqual(self.show["cues"][1]["title"], "Mix Ella Fitzgerald")

    def test_t1_3_heritage_animatrice(self):
        anims = [c for c in self.show["cues"] if c["kind"] == "animation"]
        self.assertEqual(anims[0]["title"], "Chouchoune")
        self.assertEqual(anims[1]["title"], "Chouchoune")

    def test_t1_4_ignore_non_mp3(self):
        self.assertNotIn("Showlist spectacle mercredi.pdf", [c["filename"] for c in self.show["cues"]])

    def test_t1_5_duree_vide_intro_puis_resolution_audio(self):
        intro = self.show["cues"][0]
        self.assertEqual(intro["seq"], "00")
        self.assertIsNone(intro["duration_s"])
        etat = m3.creer_etat([dict(intro)])
        m3.commander(etat, "PLAY", None, 10.0)
        m2.executer_commandes_audio(etat)
        self.assertAlmostEqual(etat["cues"][0]["duration_s"], 62.56, delta=0.5)

    def test_t1_6_t1_7_t1_8_manquant_doublon_rafraichir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "show.csv"), "w", encoding="cp1252") as f:
                f.write("#;Artiste;Chanson;Durée\n01;A;Un;00:01:00\n02;B;Deux;00:02:00\n")
            open(os.path.join(tmp, "02-premier.mp3"), "wb").close()
            open(os.path.join(tmp, "02-doublon.mp3"), "wb").close()
            sh = m1.charger_showlist(tmp)
            self.assertEqual(sh["cues"][0]["status"], "MISSING")
            self.assertEqual(sh["cues"][0]["alert"], "MP3 MANQUANT")
            self.assertEqual(sh["cues"][1]["status"], "DUPLICATE")
            self.assertEqual(sh["cues"][1]["alert"], "DOUBLON 02")
            etat = m3.creer_etat(sh["cues"])
            open(os.path.join(tmp, "01-ok.mp3"), "wb").close()
            os.remove(os.path.join(tmp, "02-doublon.mp3"))
            sh2 = m1.charger_showlist(tmp)
            m3.commander(etat, "RAFRAICHIR", sh2["cues"], 1.0)
            self.assertEqual(etat["cues"][0]["status"], "OK")
            self.assertEqual(etat["cues"][1]["status"], "OK")

    def test_t2_1_play_pause_play_stop(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "PLAY", None, 100.0)
        m3.mettre_a_jour(etat, 112.5)
        m3.commander(etat, "PAUSE", None, 112.5)
        self.assertEqual(etat["statut"], "PAUSED")
        self.assertAlmostEqual(etat["ecoule"], 12.5)
        m3.mettre_a_jour(etat, 120.0)
        self.assertAlmostEqual(etat["ecoule"], 12.5)
        m3.commander(etat, "PLAY", None, 120.0)
        m3.mettre_a_jour(etat, 122.5)
        self.assertAlmostEqual(etat["ecoule"], 15.0)
        m3.commander(etat, "STOP", None, 122.5)
        self.assertEqual(etat["statut"], "STOPPED")
        self.assertEqual(etat["ecoule"], 0.0)

    def test_t2_2_prec_suivant_arret_vs_lecture(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "SUIVANT", None, 10.0)
        self.assertEqual((etat["index"], etat["statut"]), (1, "STOPPED"))
        m3.commander(etat, "PLAY", None, 10.0)
        m3.commander(etat, "SUIVANT", None, 12.0)
        self.assertEqual((etat["index"], etat["statut"]), (2, "PLAYING"))
        m3.commander(etat, "PREC", None, 13.0)
        self.assertEqual((etat["index"], etat["statut"]), (1, "PLAYING"))

    def test_t2_3_fade_out_clic_court_vs_appui_long(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "PLAY", None, 10.0)
        m3.commander(etat, "FADE_CLIC", None, 11.0)
        self.assertEqual(etat["statut"], "PLAYING")
        self.assertGreater(etat["fade_arme"], 11.0)
        m3.commander(etat, "FADE_CLIC", None, 12.0)
        self.assertEqual(etat["statut"], "FADING")
        m3.mettre_a_jour(etat, 13.5)
        self.assertAlmostEqual(etat["volume"], 0.5, delta=0.05)
        m3.mettre_a_jour(etat, 15.0)
        self.assertEqual(etat["statut"], "GAP_WAIT")
        etat2 = m3.creer_etat(self.show["cues"])
        m3.commander(etat2, "PLAY", None, 0.0)
        m3.commander(etat2, "FADE_LONG", None, 1.0)
        self.assertEqual(etat2["statut"], "FADING")

    def test_t2_4_t2_5_modes_auto_et_manuel(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "PLAY", None, 0.0)
        m3.mettre_a_jour(etat, 5.0, audio_fini=True)
        self.assertEqual(etat["statut"], "GAP_WAIT")
        m3.mettre_a_jour(etat, 6.9)
        self.assertEqual(etat["statut"], "GAP_WAIT")
        m3.mettre_a_jour(etat, 7.1)
        self.assertEqual((etat["index"], etat["statut"]), (1, "PLAYING"))
        m3.commander(etat, "MODE", "AUTO_0S", 8.0)
        m3.commander(etat, "SELECT", 3, 8.0)
        m3.mettre_a_jour(etat, 9.0, audio_fini=True)
        self.assertEqual((etat["index"], etat["statut"]), (4, "PLAYING"))
        m3.commander(etat, "MODE", "MANUEL", 10.0)
        m3.mettre_a_jour(etat, 11.0, audio_fini=True)
        self.assertEqual((etat["index"], etat["statut"]), (5, "WAIT_PLAY"))
        self.assertTrue(m3.calculer_chronos(etat)["clignote"])

    def test_t2_6_securite_micro_animation_en_mode_auto(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "MODE", "AUTO_0S", 0.0)
        m3.commander(etat, "SELECT", 2, 0.0)
        m3.commander(etat, "PLAY", None, 0.0)
        m3.mettre_a_jour(etat, 240.0)
        self.assertEqual((etat["index"], etat["statut"]), (2, "OVERTIME"))
        m3.commander(etat, "PLAY", None, 250.0)
        self.assertEqual((etat["index"], etat["statut"]), (3, "PLAYING"))

    def test_t2_7_play_sur_mp3_manquant(self):
        cues = [{"seq": "05", "kind": "audio", "artist": "Erica", "title": "Test",
                 "duration_s": 100.0, "mp3_path": None, "filename": "", "status": "MISSING", "alert": "MP3 MANQUANT"}]
        etat = m3.creer_etat(cues)
        m3.commander(etat, "PLAY", None, 0.0)
        self.assertEqual(etat["statut"], "WAIT_PLAY")
        self.assertEqual(etat["alerte_ui"], "MP3 MANQUANT")

    def test_t2_8_taux_et_canaux_varies(self):
        for idx in (0, 3):
            cue = self.show["cues"][idx]
            pygame.mixer.music.load(cue["mp3_path"])
            pygame.mixer.music.play()
            pygame.mixer.music.stop()
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "mono_22k.wav")
            creer_wav_mono(wav, 22050, 0.25)
            pygame.mixer.music.load(wav)
            pygame.mixer.music.play()
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()

    def test_t3_1_horloge_monotone_sous_charge_cpu(self):
        etat = m3.creer_etat(self.show["cues"])
        t0 = time.monotonic()
        m3.commander(etat, "PLAY", None, t0)
        somme = sum(i * i for i in range(400000))
        self.assertGreater(somme, 0)
        t1 = time.monotonic()
        m3.mettre_a_jour(etat, t1)
        self.assertAlmostEqual(etat["ecoule"], t1 - t0, delta=0.005)

    def test_t3_2_alerte_15_secondes(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "SELECT", 1, 0.0)
        m3.commander(etat, "PLAY", None, 0.0)
        m3.mettre_a_jour(etat, 337.0)
        ch = m3.calculer_chronos(etat)
        self.assertTrue(ch["alerte_15s"])
        self.assertEqual(etat["statut"], "PLAYING")

    def test_t3_3_depassement_animation_ambre_puis_rouge(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "SELECT", 2, 0.0)
        m3.commander(etat, "PLAY", None, 0.0)
        m3.mettre_a_jour(etat, 240.0)
        m3.mettre_a_jour(etat, 245.0)
        ch_a = m3.calculer_chronos(etat)
        self.assertEqual((ch_a["restant_str"], ch_a["niveau"]), ("+00:05", "amber"))
        m3.mettre_a_jour(etat, 256.0)
        ch_r = m3.calculer_chronos(etat)
        self.assertEqual((ch_r["restant_str"], ch_r["niveau"]), ("+00:16", "red"))

    def test_t3_4_rendu_pygame_et_capture_smoke(self):
        ecran = pygame.display.set_mode((1150, 720))
        pol = {k: pygame.font.SysFont(f, sz, True) for k, f, sz in [
            ("xs", "Segoe UI", 13), ("sm", "Segoe UI", 16), ("md", "Segoe UI", 18),
            ("xl", "Segoe UI", 26), ("ch", "Consolas", 36), ("mono", "Consolas", 14)]}
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "SELECT", 3, 0.0)
        m3.commander(etat, "PLAY", None, 0.0)
        m3.mettre_a_jour(etat, 134.0)
        m2.dessiner_ecran(ecran, self.show, etat, pol, 0, 134.0)
        out_png = os.path.join(os.path.dirname(__file__), "smoke_pygame_render.png")
        pygame.image.save(ecran, out_png)
        self.assertTrue(os.path.isfile(out_png))

    def test_t3_5_durees_extremes_zero_et_dix_minutes(self):
        cues = [dict(self.show["cues"][5]),
                {"seq": "99", "kind": "audio", "artist": "X", "title": "Zero",
                 "duration_s": 0.0, "mp3_path": "x.mp3", "filename": "x.mp3", "status": "OK", "alert": ""}]
        etat = m3.creer_etat(cues)
        self.assertEqual(m3.formater_temps(cues[0]["duration_s"]), "10:19")
        m3.commander(etat, "SELECT", 1, 0.0)
        ch = m3.calculer_chronos(etat)
        self.assertEqual((ch["ratio"], ch["restant_str"]), (0.0, "-00:00"))

    def test_t3_6_fin_showlist_et_rafale_clics(self):
        etat = m3.creer_etat(self.show["cues"])
        m3.commander(etat, "SELECT", 15, 0.0)
        m3.commander(etat, "PLAY", None, 0.0)
        m3.mettre_a_jour(etat, 180.0)
        self.assertEqual(etat["statut"], "OVERTIME")
        m3.commander(etat, "PLAY", None, 185.0)
        self.assertEqual(etat["statut"], "FINISHED")
        for n in range(50):
            m3.commander(etat, "PLAY", None, 186.0 + n * 0.01)
            m3.commander(etat, "PAUSE", None, 186.0 + n * 0.01)
        self.assertIn(etat["statut"], ("PLAYING", "PAUSED", "FINISHED"))

    def test_v11_sdl_endevent_purge_sur_switch(self):
        etat = m3.creer_etat([dict(c) for c in self.show["cues"]])
        pygame.event.clear()
        m3.commander(etat, "SELECT", 5, 10.0)
        m3.commander(etat, "PLAY", None, 10.0)
        m2.executer_commandes_audio(etat)
        time.sleep(0.05)
        m3.commander(etat, "SELECT", 0, 10.1)
        m2.executer_commandes_audio(etat)
        time.sleep(0.05)
        evs = [e.type for e in pygame.event.get()]
        self.assertNotIn(m2.END_EVENT, evs)
        self.assertEqual((etat["index"], etat["statut"]), (0, "PLAYING"))
        m3.commander(etat, "SUIVANT", None, 10.2)
        m2.executer_commandes_audio(etat)
        time.sleep(0.05)
        self.assertNotIn(m2.END_EVENT, [e.type for e in pygame.event.get()])
        self.assertEqual((etat["index"], etat["statut"]), (1, "PLAYING"))
        m3.commander(etat, "STOP", None, 10.3)
        m2.executer_commandes_audio(etat)

    def test_v11_warn_ratio_dynamique(self):
        etat = m3.creer_etat([dict(c) for c in self.show["cues"]])
        self.assertEqual(m3.calculer_chronos(etat)["warn_ratio"], 0.0)
        m3.commander(etat, "SELECT", 3, 0.0)
        self.assertAlmostEqual(m3.calculer_chronos(etat)["warn_ratio"], 15.0 / 312.0, delta=1e-4)
        m3.commander(etat, "SELECT", 5, 0.0)
        self.assertAlmostEqual(m3.calculer_chronos(etat)["warn_ratio"], 15.0 / 619.0, delta=1e-4)
        etat_court = m3.creer_etat([{"seq": "01", "kind": "audio", "duration_s": 10.0}])
        self.assertEqual(m3.calculer_chronos(etat_court)["warn_ratio"], 1.0)

    def test_v11_mode_manuel_animation_et_standby(self):
        etat = m3.creer_etat([dict(c) for c in self.show["cues"]])
        m3.commander(etat, "MODE", "MANUEL", 0.0)
        m3.commander(etat, "SELECT", 1, 0.0)
        self.assertEqual(etat["statut"], "WAIT_PLAY")
        self.assertTrue(m3.calculer_chronos(etat)["clignote"])
        m3.commander(etat, "SUIVANT", None, 1.0)
        self.assertEqual((etat["index"], etat["statut"]), (2, "PLAYING"))
        m3.commander(etat, "STOP", None, 2.0)
        self.assertEqual(etat["statut"], "STOPPED")
        m3.commander(etat, "SUIVANT", None, 3.0)
        self.assertEqual((etat["index"], etat["statut"]), (3, "WAIT_PLAY"))
        self.assertTrue(m3.calculer_chronos(etat)["clignote"])
        m3.commander(etat, "SELECT", 1, 4.0)
        m3.commander(etat, "PLAY", None, 4.0)
        m3.mettre_a_jour(etat, 5.0, audio_fini=True)
        self.assertEqual((etat["index"], etat["statut"]), (2, "PLAYING"))

    def test_v12_blocage_multi_csv(self):
        vendredi_dir = os.path.abspath(os.path.join(ROOT, "..", "src", "Vendredi"))
        with self.assertRaises(ValueError):
            m1.charger_showlist(vendredi_dir)
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "a.csv"), "w", encoding="utf-8").close()
            open(os.path.join(tmp, "b.csv"), "w", encoding="utf-8").close()
            with self.assertRaises(ValueError):
                m1.charger_showlist(tmp)

    def test_v12_chargement_jeudi(self):
        jeudi_dir = os.path.abspath(os.path.join(ROOT, "..", "src", "Jeudi"))
        sh = m1.charger_showlist(jeudi_dir)
        self.assertEqual((sh["title"], sh["date"], sh["venue"]), ("Jeudi", "2026-12-17", "Restaurant chez Jimmy's"))
        self.assertEqual(len(sh["cues"]), 10)
        audios = [c for c in sh["cues"] if c["kind"] == "audio"]
        self.assertEqual(len(audios), 7)
        self.assertTrue(all(c["status"] == "OK" for c in audios))
        self.assertEqual(sh["cues"][2]["title"], "Michel Dorion")
        self.assertEqual((sh["cues"][5]["kind"], sh["cues"][5]["title"]), ("entracte", "Entracte 15 min"))
        self.assertEqual(sh["cues"][9]["title"], "Chouchoune")
        self.assertAlmostEqual(pygame.mixer.Sound(sh["cues"][0]["mp3_path"]).get_length(), 33.5, delta=0.5)


def lancer_benchmarks():
    pygame.mixer.init(44100, -16, 2, 1024)
    t0 = time.perf_counter()
    show = m1.charger_showlist(MERCREDI_DIR)
    ms_m1 = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    len_intro = pygame.mixer.Sound(show["cues"][0]["mp3_path"]).get_length()
    ms_sound = (time.perf_counter() - t1) * 1000
    etat = m3.creer_etat(show["cues"])
    m3.commander(etat, "PLAY", None, 0.0)
    t2 = time.perf_counter()
    for i in range(10000):
        m3.mettre_a_jour(etat, i * 0.001)
        m3.calculer_chronos(etat)
    ms_ticks = (time.perf_counter() - t2) * 1000
    pygame.mixer.quit()
    print(f"\n[BENCH PYTHON] M1 ingestion Mercredi: {ms_m1:.2f} ms | Sound(00)={len_intro:.2f}s en {ms_sound:.2f} ms | 10k ticks M3: {ms_ticks:.2f} ms")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestStagePlayerTN1)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    lancer_benchmarks()
    sys.exit(0 if res.wasSuccessful() else 1)
