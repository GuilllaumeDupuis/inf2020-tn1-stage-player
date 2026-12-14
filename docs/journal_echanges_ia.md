# Journal synthétique des échanges avec l'IA — INF 2020 (TN1)

**Étudiant :** Guillaume Dupuis  
**Cours :** INF 2020 — *Programmation d'applications avec Python : des jeux au Web* (Université TÉLUQ)  
**Outillage IA :** Google Gemini (via Antigravity IDE)  
**Période :** 13–14 décembre 2026  

Ce document consigne les principaux échanges de conception, d'implémentation, de débogage UAT et d'arbitrage UX ayant mené à la version finale `v1.2` de **Showtime! Stage Player**.

---

## 1. Recadrage de portée & choix du deuxième langage (13 déc. 2026)

* **Requête (Guillaume) :**  
  *« Après le travail exploratoire, j'ai dû repenser la portée pour respecter la limite de 20 pages. Je propose de centrer le TN1 sur le Stage Player découpé en 3 modules : (1) ingestion de showlist CSV + matching MP3 + animations/entractes, (2) contrôles média & affichage 2D coulisse, (3) suivi de playlist et chronos temps réel. Validation du 2e langage (Option A : Web App locale HTML5/CSS3/JS) et de la règle : la fin d'une animation attend toujours PLAY. »*
* **Réponse & décision (Gemini → Guillaume) :**  
  Validation du recadrage en 3 modules autonomes (~60–150 lignes chacun), abandon de Dart/Google Apps Script (contraintes CORS/cloud pour fichiers MP3 locaux) au profit d'une Web App locale HTML5/CSS3/JS, création du mock-up épuré `docs/schema_stage_player_v2.png` (polices Inter + JetBrains Mono) et formalisation de la matrice de 22 cas de tests (`docs/tn1_plan_test.xlsx`).

---

## 2. Architecture modulaire, contrainte pédagogique & lancement hybride Web (14 déc. 2026 — matin)

* **Requête (Guillaume) :**  
  *« Propose-moi l'architecture modulaire en 3 fichiers pour Python 3.14 (`pygame-ce`) et la Web App locale avant de coder. Respecte les conventions du cours INF 2020 (semaines 1–4 : structures explicites, pas de fonctionnalités avancées non expliquées). Explique-moi les subtilités d'exécution locale (`file://` vs `localhost`) par rapport à Google Apps Script. »*
* **Réponse & décision (Gemini → Guillaume) :**  
  * **Python :** séparation stricte `m1_showlist.py` / `m2_stage_ui.py` / `m3_scheduler.py` reposant sur des dictionnaires (`dict`) et fonctions pures sans variable `global`.
  * **Web App (Option 3 Hybride) :** `<script defer>` classiques (évite le blocage CORS des ES-modules sous `file://`), combinés à `window.showDirectoryPicker()` sous `http://localhost:8000` (`Lancer_Web_Player.bat`) avec repli automatique `<input webkitdirectory>`.

---

## 3. Débogage UAT : bug `END_EVENT` de `SDL_mixer` & améliorations visuelles (14 déc. 2026)

* **Requête (Guillaume) :**  
  *« Retour de mes tests manuels (UAT) sur Python : `SUIVANT` retombe parfois en standby et le clic sur `00 **INTRO**` depuis la piste `04` saute directement sur `01`. Par ailleurs, ajouter des icônes vectorielles propres sur les boutons, aligner dynamiquement la marque `-0:15` et corriger le mode `MANUEL` sur les segments sans audio. »*
* **Réponse & décision (Gemini → Guillaume) :**  
  * **Cause racine reproduite sur `pygame-ce 2.5.8` :** `pygame.mixer.music.stop()` déclenche le hook C `Mix_HookMusicFinished`, qui empilait un faux `END_EVENT` (`32866`) dans la file Pygame après le changement de piste. Corrigé par `set_endevent(0)` avant `stop()`/`unload()` + `pygame.event.clear(END_EVENT)` avant `play()` (problème inexistant côté Web `HTMLAudioElement`).
  * Ajout de `warn_ratio = min(1.0, 15.0 / duration_s)` dans M3 (Python & JS), icônes vectorielles (`pygame.draw` + `<svg>` inline) et captures automatisées (`pygame`+`ffmpeg` et Chrome Headless CDP).

---

## 4. Arbitrage UX : sélecteur `DOSSIER`, jeu `Jeudi` et blocage multi-CSV `Vendredi` (14 déc. 2026)

* **Requête (Guillaume) :**  
  *« Pour faciliter l'évaluation par le correcteur, ajouter un sélecteur de dossier entre 2 spectacles (`Mercredi` et `Jeudi`), bloquer explicitement tout dossier contenant plus d'un `.csv` (le browsing complet viendra avec la future BD), créer un dossier `Vendredi` à 2 `.csv` pour le démontrer, affiner l'icône `FADE-OUT` (haut-parleur + barres décroissantes) et ajouter un ascenseur visuel sur la `SHOW LIST`. »*
* **Réponse & décision (Gemini → Guillaume) :**  
  * Bouton `DOSSIER` (`tkinter.filedialog.askdirectory` en Python / `showDirectoryPicker` en Web), invariant `1 dossier = 1 .csv` remonté en alerte UI rouge sans troncature (`82` car.), ascenseur cliquable + compteur `SHOW LIST (1–6 / 16)`, et validation complète (`24/24` tests Python + `9/9` tests Node.js + Chrome CDP).

---

## 5. Rédaction & vérification du rapport final (14 déc. 2026)

* **Requête (Guillaume) :**  
  *« Relecture du rapport Word (tableaux imbriqués, section Résultats, glossaire dont la définition d'horloge monotone, sélection d'exemples d'échanges IA et structuration du dépôt GitHub public). »*
* **Réponse & décision (Gemini → Guillaume) :**  
  Revue critique du brouillon, structuration factuelle des résultats par module, définition technique de l'horloge monotone et assemblage du présent dépôt GitHub avec pistes MP3 synthétiques libres de droits.
