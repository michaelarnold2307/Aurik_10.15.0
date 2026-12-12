# Aurik 10 — Domänen-/Deploy-Inventur der ML-Modelle

> **Auftrag:** read-only Inventur (taskKind `research`). Keine Änderungen, keine
> Pipeline-Läufe, keine Messungen, kein Training. Konkreter Watchdog-Dialog
> (Mess-Lauf) wurde **nicht** gestört.
> **Arbeitssprache:** Deutsch. Unbekanntes als `unbekannt` geführt (§III.13
> (copilot-instructions.md) — nie ersatzweise „sprache“).

## 0. Methodik & Quellen

- **Domäne** aus `.github/ML_MODEL_DOMAIN_REGISTRY.md` (normativ, Stand 2026-10-13 + Nachträge).
- **Fingerabdruck** aus `.github/ML_ARTIFACT_FINGERPRINTS.md` (am Artefakt gemessen, §III.13).
- **Deploy/Verdrahtung** per `grep` nach Verzeichnis-/Artefaktnamen über
  `backend/core/`, `plugins/`, `denker/` (verifiziert am Ist-Code, nicht aus Doku übernommen).
- **Register-Zeilen** (D-K0-… / D-K1-… / D-K2-… / D-K3-… / D-K4-…) aus
  `.github/SOTA_DEFICIT_REGISTER.md`.
- `scripts/model_inventory.py` wurde **nicht** ausgeführt (das Skript lädt für die
  Artefakt-Probe torch/ONNX-Runtime; gemäß Auftrag nur Markdown-Registries gelesen).

### ⛔ Wichtiger Struktur-Befund (Bestandsdiskrepanz)

Die Aufgabe nimmt „~62 Modellverzeichnisse unter `models/`“ an. **Der tatsächlich
im Arbeitsbaum liegende `models/`-Bestand ist kleiner:** `git ls-files models/`
und `ls models/` zeigen **26 Top-Level-Verzeichnisse + 2 lose Dateien**
(`defect_crnn.pt`, `manifest.json`).

Die Regimente `ML_MODEL_DOMAIN_REGISTRY.md` (96 Modell-Zeilen) und
`ML_ARTIFACT_FINGERPRINTS.md` (95 Verzeichnisse, 495 Artefakte, 60 GB) beschreiben
einen **logischen Gesamtbestand**, der die großen Gewichtsdateien
(`/models/*` ist gemäß Register `D-K4-3`-Umfeld teils `.gitignore`-d) nur teilweise
enthält. Die nachfolgende Tabelle bildet deshalb die **26 im Arbeitsbaum real
vorhandenen Top-Level-Einträge** ab (= „alle Top-Level-Modellverzeichnisse“ der
Ist-Aufnahme). Verzeichnisse, die nur in den Regimenten, aber nicht im
Arbeitsbaum liegen, werden in §5 separat als „Registry-von-nicht-lokal“ gelistet,
damit die Akzeptanzkriterien (Vollständigkeit + Lücken) belegt sind.

---

## 1. Haupttabelle — Top-Level-Einträge unter `models/` (26 Verzeichnisse + lose Dateien)

Legende:
- **Domäne:** `musik` / `sprache` / `gemischt` (Sprach-Basis+Musik-Variante) /
  `audio-allgemein` / `unbekannt`.
- **Deploy:** `verdrahtet` (Produktionspfad lädt das Artefakt) ·
  `verdrahtet-gate-offen` (Loader vorhanden, Aktivierungs-Flag `use_*` Default AUS) ·
  `witness` (Zeuge, report-only, verändert das Signal nicht) ·
  `nicht verdrahtet` (kein Produktionskonsument).

| Verzeichnis / lose Datei | Domäne (Registry) | Deploy-Status (grep-belegt) | Fingerabdruck vorhanden | Register-Zeile(n) |
| --- | --- | --- | --- | --- |
| `applade/` | musik (port == aspade-Deklipper, SHA `8161ed93…`) | verdrahtet via `plugins/aspade_declipper_plugin.py` (A-SPADE-Port) | ja | D-K4-1 (A-SPADE-Challenger, Flag AUS) |
| `aspade/` | musik (A-SPADE Deklipper) | verdrahtet (`plugins/aspade_declipper_plugin.py` + `backend/core/dsp/aspade_declipper.py`) | ja | D-K4-1 |
| `ast/` | audio-allgemein (AudioSet, 527 Klassen) | verdrahtet (`backend/core/ast_audio_set_classifier.py`, Witness/Tagger) | ja | (AudioSet-Tagger, durch PANNs abgedeckt — D-K3-102) |
| `basicpitch/` | musik (spotify/basic-pitch) | verdrahtet (`plugins/basicpitch_plugin.py`, Pitch-Witness) | ja | — |
| `bigvgan/` | **unbekannt** (Basis; LibriTTS „sprache“ architektur-widerlegt, §4a) | verdrahtet (Basis-ONNX, `plugins/bigvgan_v2_plugin.py`, Flag `BIGVGAN_V2_HR_ACTIVATED=True`); F3-Finetune **nicht verdrahtet** | ja | D-K0-1, D-K0-2 |
| `bw_reconstructor/` | musik (MUSDB18-HQ) · Synthetik-Varianten `unbekannt` | verdrahtet (MUSDB-`bw_reconstructor.onnx`); v5-Synthetik `use_bw_v5=False` | ja | D-K0-7 (Archiv), D-K1-1, D-K1-5 |
| `cantus/` | musik (Gesangsrestaurierung, MERT-DiT) | verdrahtet-gate-offen (Zoo-Status nicht `active`, `plugins/cantus_plugin.py` Fallback) | ja | D-K4-16 |
| `cqtdiff/` | musik (MAESTRO) | verdrahtet (`plugins/cqtdiff_plugin.py`, `backend/core/model_zoo_registry.py`) | ja | — |
| `ddsp_predictor/` | musik (MUSDB18-HQ) | **nicht verdrahtet** (val_MAE ohne Skill) | ja | D-K0-6 (bewusst-akzeptiert) |
| `de_crackle/` | musik (VinylNet v4, MUSDB18-HQ + synthet. Vinyl) | verdrahtet (`backend/core/phases/phase_68_vinylnet_decrackle.py`) | ja | D-K1-4 |
| `deepfilternet_v3_ii/` | gemischt (DFN-3 Sprach-Basis + `finetuned/` Musik) | verdrahtet (`finetuned/` geladen, `plugins/deepfilternet_v3_ii_plugin.py`) | ja | D-K2-5-Kontext (RIR), sonst Musik-Finetune aktiv |
| `demucs/` | musik (MUSDB, htdemucs_6s) | verdrahtet (`plugins/htdemucs_plugin.py`, `backend/core/dsp/sota_vocal_separator.py`) | ja | D-K0-Demucs-Incumbent (vs. SCNet) |
| `diffwave/` | gemischt (DiffWave Sprach-Vocoder + Vokal-Inpaint-Finetune) | verdrahtet (nur Vocal-Inpaint, `backend/core/dsp/diffwave_torch_inpaint.py`) | ja | — |
| `flashsr/` | musik (FlashSR-F4, MUSDB18-HQ) | verdrahtet (`plugins/flashsr_plugin.py`, `backend/core/dsp/flashsr_residual.py`) | ja | — |
| `gacela/` | musik (MAESTRO) | verdrahtet (`plugins/gacela_plugin.py`) | ja | — |
| `hifi_gan/` | **unbekannt** (HiFi-GAN-Topologie, „UNIVERSAL_V1“ widerlegt, §4a) | verdrahtet (`backend/core/dsp/sota_speech_superres.py`) als unbelegter Signalpfad (§V6-Fallback) | ja | D-K0-2-Kontext, D-K2-1 (unbelegte Domäne) |
| `mert_denoiser/` | musik (MERT-basierter Musik-Denoiser) | verdrahtet (`plugins/mert_denoiser_plugin.py`) | ja | — |
| `miipher_dit/` | musik (MUSDB18-HQ vocals; Flow-Matching Gesang) | verdrahtet (**AKTIV** `use_miipher_dit=True`, `plugins/miipher_dit_plugin.py`, `gpu_model_registry.py`) | ja | D-K0-4 (whisper_denoiser, deprecated) |
| `mp_senet/` | musik (Musik-Finetune; Sprach-Basis `mpsenet` getrennt) | verdrahtet (`plugins/mp_senet_plugin.py`, `finetuned/mp_senet_musik.onnx`) | ja | — |
| `muq_mulan/` | musik (Tencent MuQ-MuLan, Musik-Embedding) | verdrahtet (`plugins/muq_mulan_plugin.py`, `muq_plugin.py`, Torch-ROCm-Kern) | ja | D-K4-11 (Preference-Orakel-Embedding) |
| `nvsr/` | musik-Alias (`nvsr.onnx` == FlashSR-Export) · `nvsr.ts` echtes NVSR `unbekannt` | verdrahtet als Escalation (`plugins/nvsr_plugin.py`, `nvsr.onnx`); `nvsr.ts` **archiviert/verwaist** | ja | D-K2-4, D-K0-10 |
| `resemblyzer/` | sprache (GE2E/LibriSpeech) — Witness | witness (`plugins/resemblyzer_plugin.py`; `use_resemblyzer_music=False`) | ja | D-K4-5 |
| `scnet_4stems/` | musik (SCNet 4-stem, A/B-gewonnen) | verdrahtet-gate-offen (**gesperrt** `use_scnet_music=False`, `plugins/scnet_plugin.py`) | ja | D-K0-5 |
| `singmos/` | musik (SingMOS Pro, Gesangs-MOS) — Witness | witness (`plugins/versa_plugin.py`, `backend/core/dsp/music_mos_oracle.py`) | ja | D-K4-6 |
| `symphonia/` | musik (Instrumentalrestaurierung) | verdrahtet-gate-offen (Zoo-Status nicht `active`, `plugins/symphonia_plugin.py` Fallback) | ja | D-K4-16 |
| `whisper/` | sprache (Whisper-Tiny) — Witness | witness (Wortgrenzen/Lyrics, `plugins/lyrics_transcriber_plugin.py`, `whisper_denoiser_plugin.py`) | ja | D-K2-4-Kontext (Witness) |
| `defect_crnn.pt` (lose) | musik (Defekt-CRNN, `train_defect_crnn`) | verdrahtet-gate-offen (Challenger hinter `use_defect_crnn`, Default AUS) | ja | D-K4-12 (Flag-Buchung) |
| `manifest.json` (lose) | — (kein Modellartefakt) | — (Manifest/Metadaten) | ja (kein Artefakt, Kuratierungs-Manifest) | — |

---

## 2. Fokus (a) — K0 „stilles Kapital“ (trainiert vorhanden, aber NICHT im Produktionspfad verdrahtet)

Gemäß `.github/SOTA_DEFICIT_REGISTER.md` K0-Klasse. Vollständige Liste (inkl. der
im Arbeitsbaum nicht als eigene Datei sichtbaren, aber register-belegten):

| D-ID | Artefakt | Befund (Deploy) | Status |
| --- | --- | --- | --- |
| D-K0-1 / D-K0-2 | `bigvgan_v2_f3.onnx` (BigVGAN-F3 Musik-Finetune) | exportiert + paritätsbewiesen, **nicht verdrahtet** (Basis bleibt aktiv) | geschlossen (K0-C NO-GO) |
| D-K0-3 | `sgmse_plus` Musik-Core | **nicht aktiv** (`use_sgmse_musik=False`) | geschlossen (K0-B NO-GO) |
| D-K0-4 | `miipher_dit/whisper_denoiser_best.pt` | `use_whisper_denoiser=False` (deprecated), archiviert | geschlossen |
| D-K0-6 | `ddsp_predictor/c4_head.pth` | **nicht verdrahtet** (val_MAE ohne Skill) | bewusst-akzeptiert |
| D-K0-7 | `_archive_20260920/` (26 Artefakte) | Kein Deploy — Herkunfts-/Generationsbelege | geschlossen (je Gruppe dokumentiert) |
| D-K0-8 | `medium_shallow_v1.joblib` | **kein Konsument** (`medium_classifier.py` nutzt CLAP) | in-arbeit |
| D-K0-9 | `ear_vae2_upstream/` | Herkunfts-/Vergleichsbestand, NO-GO v2 (v1-Finetune aktiv) | geschlossen |
| D-K0-10 | `nvsr/nvsr.ts` (echtes NVSR) | **verwaist/archiviert**, kein Ladepfad | geschlossen |

> Der K0-Kern im **Ist-Arbeitsbaum** (tatsächlich sichtbare Dateien): `bigvgan_v2_f3.onnx`
> (nicht via `git ls-files` geführt → liegt lokal), `ddsp_predictor/c4_head.pt`
> (geführt, aber unverdrahtet). SCNet (`scnet_4stems`) ist **verdrahtet aber gesperrt**
> — kein „stilles Kapital“ im engeren Sinn, sondern ein hinter Never-worsen/K0-A
> NO-GO gesperrter Kandidat. `cantus`/`symphonia` sind **trainiert + verdrahtet-gate-offen**
> (Zoo-Status nicht `active`) = Aktivierungs-Evidenz-Lücke, nicht Gewichte-Lücke (D-K4-16).

---

## 3. Fokus (b) — Verzeichnisse ohne Registry-Zeile UND ohne Fingerabdruck (Gate-Risiko P1/P2)

Im Arbeitsbaum vorhandene Top-Level-Einträge, denen **beide** Nachweise fehlen:

- **Keine.** Alle 26 Verzeichnisse + beide lose Dateien haben eine Registry-Zeile
  UND einen Fingerabdruck-Eintrag in `ML_ARTIFACT_FINGERPRINTS.md`.

> Hinweis zur P1/P2-Gate-Logik: Das SOTA-Defizit-Gate prüft P1 = „jedes
> `models/`-Verzeichnis hat eine Registry-Zeile“ und P2 = „… einen
> Fingerabdruck“. Für den **Ist-Arbeitsbaum** (26 Verzeichnisse) ist dies erfüllt.
> Der **logische** Gesamtbestand der Regimente (95 Verzeichnisse) enthält dagegen
> Verzeichnisse ohne Modellartefakt bzw. mit `unbekannt`-Domäne, die in
> `ML_MODEL_DOMAIN_REGISTRY.md §5a` explizit dokumentiert sind:
> `ear_vae2_upstream`, `hubert`, `rvc`, `diffwave_vocal_inpaint` (nur `.train_job.lock`),
> `_archive_20261028`. Diese liegen **nicht** im Arbeitsbaum und sind daher für die
> vorliegende Ist-Aufnahme nicht „Present/Verdrahtet“-relevant; sie bleiben aber
> Gate-Risiken, falls sie wieder eingecheckt werden.

---

## 4. Fokus (c) — deplojte Modelle ohne Register-Zeile (Alle-Pfade-Pflicht-Verstoß)

- **Im Arbeitsbaum: keine** deplojten Artefakte ohne Register-Zeile gefunden.
  Jedes verdrahtete Artefakt (Tabelle §1) besitzt eine Domänen-Registry-Zeile.
- **Hinweis Schalter-Buchung (D-K4-12):** 18 von 41 `use_*`-Schaltern waren
  historisch nicht namentlich im Register geführt (u. a. `use_era_crnn`,
  `use_defect_crnn`, `use_loudness_dpn`, `use_rt60_regressor`, 7 Witness-Kanäle).
  Register gibt den Ist-Stand als **„P3 GELANDET 2026-12-05: alle gebucht, Gate 0
  Verstöße“** an. Im Arbeitsbaum führt das lose Artefakt `defect_crnn.pt` einen
  solchen Challenger-Flag (`use_defect_crnn`, Default AUS) — dessen Artefakt ist
  im Fingerabdruck-Dokument erfasst („Lose Artefakte in `models/`“), Registry-Zeile
  über D-K4-12/D-K1-3-Kontext; `era_crnn.pt`/`loudness_dpn.pt`/`material_crnn.pt`
  werden im Code referenziert (`backend/core/era_classifier.py`,
  `deep_loudness_net.py`, `music_model_flags.py`), liegen aber **nicht** als
  geführte `models/`-Dateien im Arbeitsbaum (→ potenzielle Versorgungs-Lücke beim
  Deploy, da die Challenger-Pfade `_P("models/era_crnn.pt")` etc. ein Artefakt
  erwarten, das hier fehlt).

---

## 5. Registry-/Fingerprint-Verzeichnisse OHNE Ist-Bestand (nur „logisch“, nicht lokal)

Diese Verzeichnisse erscheinen in `ML_MODEL_DOMAIN_REGISTRY.md` und/oder
`ML_ARTIFACT_FINGERPRINTS.md`, sind aber **nicht** im Arbeitsbaum (`git ls-files
models/`) und damit für eine Ist-Deploy-Inventur „nicht vorhanden“. Aufgeführt für
Vollständigkeit und als Gate-Risiko-Hinweis (§3):

`aero`, `apollo`, `audioldm2`, `ast_perceptual_base`, `banquet`, `beats`, `bs_roformer`,
`clap`, `crackle_texture_removal`, `crepe`, `dac`, `ear_vae`, `ear_vae2_upstream`,
`era_classifier`, `fcpe`, `forensics`, `gacela_upstream`, `gender_head`,
`harmonic_inpainting`, `hubert`, `kim_inst`, `kim_vocal_2`, `klassen_koepfe`,
`matchering2.0`, `melbandroformer`, `mert`, `mert-v1-330m`, `mpsenet`, `muq_eval`,
`nara_wpe`, `ohr`, `panns`, `rmvpe`, `rt60`, `rvc`, `sgmse_plus`, `silero`,
`tf_gridnet`, `tf_gridnet_v2`, `tp_v2`, `utmosv2`, `uvr_mdx_net`, `versa`, `vocos`,
`vocos_48khz`, `wav2vec2`, `wav2vec2-base`, `wf4_warp_head`, `witness_*` (19 Stück),
`_archive_20260920`, `_archive_20261028`.

> `denker/rekonstruktions_denker.py` referenziert `models/vocos_48khz/finetune/
> vocos_48khz_music_ft.onnx` — ein **deplojter Pfad im Denker**, dessen Artefakt im
> Arbeitsbaum fehlt. Dies ist ein konkreter „Alle-Pfade-Pflicht“-Kandidat im
> Ist-Aufnahme-Sinn (versorgungsseitig), siehe §4-Hinweis.

---

## 6. Akzeptanzkriterien — Selbstprüfung

1. **Alle Top-Level-Modellverzeichnisse erfasst (Anzahl belegt):** ja — 26 Verzeichnisse
   + 2 lose Dateien, per `ls`/`git ls-files` belegt (§0 Struktur-Befund).
2. **Domäne + Deploy-Status je Verzeichnis:** ja — Tabelle §1, Status grep-belegt.
3. **K0-Liste vollständig:** ja — §2 listet D-K0-1…D-K0-10.
4. **Registry-/Fingerprint-Lücken explizit gelistet:** ja — §3 (keine im Arbeitsbaum),
   §4 (Schalter/versorgungs-Lücken), §5 (nicht-lokale Verzeichnisse).

## 7. Offene Produkt-/Entscheidungs-Punkte

- **Bestandsdiskrepanz 26 (lokal) vs. 95 (Register):** Ist die „~62 Modelle“-Prämisse
  der Aufgabe überholt, oder fehlen Gewichtsdateien im Arbeitsbaum (`.gitignore`)?
  Entscheidung nötig, ob die Inventur auf Ist-Bestand oder auf den logischen
  Register-Gesamtbestand zielen soll.
- **Versorgungs-Lücken der Challenger-Pfade** `era_crnn.pt` / `loudness_dpn.pt` /
  `material_crnn.pt` und des Denker-Pfads `vocos_48khz_music_ft.onnx`: Artefakte im
  Code referenziert, aber nicht im Arbeitsbaum geführt.
- **D-K4-16 (Cantus/Symphonia):** Aktivierungs-Evidenz (nicht Gewichte) fehlt — Zoo-Status
  `active`-Flip an §4-Hör-Gate gebunden.
