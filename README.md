# Showtime! Stage Player — INF 2020 (Travail noté 1)

**Étudiant :** Guillaume Dupuis  
**Cours :** INF 2020 — *Programmation d'applications avec Python : des jeux au Web* (Université TÉLUQ)  
**Tuteur :** Miloud Mihoubi  
**Professeur responsable :** Daniel Lemire  

Implémentation comparative de **Showtime! Stage Player** (console de régie scénique en mode coulisse sombre haute visibilité) en **Python 3.14 (`pygame-ce 2.5.8`)** et en **Web App locale (HTML5 / CSS3 / JavaScript vanilla)**, découpée en 3 modules autonomes :

1. **Module 1 — Gestion du showlist (`m1_showlist`) :** ingestion `.csv` Excel FR (`Windows-1252` / `UTF-8`, `;` ou `,`), appariement déterministe des `.mp3` sur les 2 premiers chiffres (`00`–`99`), héritage automatique de l'animatrice, détection `MP3 MANQUANT`, `DOUBLON` et blocage multi-CSV.
2. **Module 2 — Contrôles média & interface 2D (`m2_stage_ui`) :** console coulisse haute visibilité (`PLAY`, `PAUSE`, `STOP`, `PRÉC.`, `SUIVANT`, `FADE-OUT` 3 s sur appui long ou confirmation, modes `AUTO 2 s` / `AUTO 0 s` / `MANUEL`, sécurité micro en fin d'animation, sélecteur `DOSSIER` et `RAFRAÎCHIR`).
3. **Module 3 — Suivi playlist & chronos temps réel (`m3_scheduler`) :** machine d'états et chronomètres sur horloge monotone (`time.monotonic()` / `performance.now()`), alerte visuelle dynamique `-0:15`, dépassement d'animation (`+00:01..+00:15` ambré, `+00:16+` rouge) et suivi dynamique de la `SHOW LIST`.

---

## Structure du dépôt

```text
inf2020-tn1-stage-player/
├── README.md
├── stage_player/
│   ├── python/
│   │   ├── m1_showlist.py              # Module 1 (Python)
│   │   ├── m2_stage_ui.py              # Module 2 (Python / pygame-ce)
│   │   ├── m3_scheduler.py             # Module 3 (Python)
│   │   └── Lancer_Python_Player.bat    # Lancement rapide Windows
│   ├── web/
│   │   ├── index.html                  # Structure HTML5 + icônes SVG
│   │   ├── styles.css                  # Thème sombre coulisse CSS3
│   │   ├── m1_showlist.js              # Module 1 (JavaScript)
│   │   ├── m2_stage_ui.js              # Module 2 (JavaScript / HTML5 Audio)
│   │   ├── m3_scheduler.js             # Module 3 (JavaScript)
│   │   └── Lancer_Web_Player.bat       # Serveur local http://localhost:8000
│   └── tests/
│       ├── test_stage_player.py        # 24 tests unitaires Python + benchmarks
│       ├── test_stage_player.js        # 9 tests parité Node.js + benchmarks
│       ├── capture_demo_python.py      # Génération captures Python + ffmpeg
│       ├── capture_demo_web.mjs        # Validation & captures Chrome CDP
│       └── captures/                   # 6 captures PNG + 2 démos vidéo MP4
├── src/
│   ├── tn1 template showlist.xlsx      # Gabarit officiel Excel
│   ├── Mercredi/                       # Spectacle 1 (16 événements, 14 MP3 démo)
│   ├── Jeudi/                          # Spectacle 2 (10 événements, 7 MP3 démo)
│   └── Vendredi/                       # Cas limite : 2 fichiers .csv (blocage explicite)
└── docs/
    ├── tn1_plan_test.xlsx              # Plan de tests détaillé (22/22 PASS)
    ├── schema_stage_player_v2.png      # Mock-up de conception pré-codage
    └── journal_echanges_ia.md          # Journal verbatim complet (5 sessions, 41 échanges)
```

> **Note sur les fichiers audio (`src/Mercredi/` et `src/Jeudi/`) :** Pour respecter les droits d'auteur sur un dépôt public, les pistes commerciales utilisées lors des tests locaux ont été remplacées par des fichiers `.mp3` synthétiques libres de droits portant exactement les mêmes noms (`00`–`13` et `00`–`06`), permettant d'exécuter et de tester intégralement les deux applications dès le téléchargement.

---

## Exécution rapide

### Version Python (`pygame-ce`)
Prérequis : Python 3.10+ et `pygame-ce` (`pip install pygame-ce`).
```bash
python stage_player/python/m2_stage_ui.py src/Mercredi
```
*(Ou double-cliquer sur `stage_player/python/Lancer_Python_Player.bat` sous Windows pour ouvrir le sélecteur de dossier.)*

### Version Web App locale (HTML5 / CSS3 / JS)
* **Recommandé :** double-cliquer sur `stage_player/web/Lancer_Web_Player.bat` (lance `http://localhost:8000` et active `showDirectoryPicker()` + `RAFRAÎCHIR` en 1 clic), puis cliquer sur **DOSSIER** et choisir `src/Mercredi`, `src/Jeudi` ou `src/Vendredi`.
* **Alternatif :** ouvrir directement `stage_player/web/index.html` dans Chrome/Edge (repli automatique via `<input webkitdirectory>`).

### Exécution des tests automatisés
```bash
python stage_player/tests/test_stage_player.py
node stage_player/tests/test_stage_player.js
```

---

## Captures & démos

* Captures Python : `stage_player/tests/captures/py_01_playback.png`, `py_02_overtime_alert.png`, `py_03_fade_warn15.png` et vidéo `demo_python_stage_player.mp4`.
* Captures Web App : `stage_player/tests/captures/web_01_playback.png`, `web_02_intro_warn24.png`, `web_03_manual_standby.png` et vidéo `demo_web_stage_player.mp4`.

---

## Déclaration relative à l'utilisation de l'intelligence artificielle

> **Déclaration relative à l'utilisation de l'intelligence artificielle :** Ce travail a été développé sous Antigravity IDE avec l'assistance de Google Gemini. L'IA a été mise à contribution pour l'échafaudage architectural, la génération du code Python et HTML/CSS/JavaScript à partir des spécifications rédigées par l'étudiant, le débogage suite aux tests manuels (UAT) et l'automatisation des tests et captures. L'ensemble des algorithmes, structures de données et choix d'implémentation a été entièrement validé, testé, adapté et maîtrisé par l'étudiant. Le journal des échanges est disponible dans [`docs/journal_echanges_ia.md`](docs/journal_echanges_ia.md).
