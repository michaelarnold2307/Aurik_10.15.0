# SeedVR2 verworfen — Domänen-Analyse und Entscheidung (2026-12-16)

**Auftrag:** Analyse, ob `models/seedvr2/` einen nennenswerten Nutzen für den
Wohlklang des menschlichen Gehörs bei Musik hat; falls ja: SOTA-2026-Einbindung.
**Ergebnis:** **Verworfen.** Kein Audio-Signalpfad-Nutzen; das Artefakt wurde
aus `models/` entfernt (User-Entscheid 2026-12-16, zweite Direktive „Verwerfe
SeedVR2").

## 1. Artefakt-Befund (am Artefakt gemessen, §III.13 (copilot-instructions.md))

- **Ordner:** `models/seedvr2/` — `seedvr2_ema_7b_fp16.safetensors` (16,5 GB),
  `seedvr2_ema_7b_sharp_fp16.safetensors` (16,5 GB), `ema_vae_fp16.safetensors`
  (0,5 GB), README (Modellkarte), gitattributes. Gesamt ~32 GB.
- **Modellkarte (HuggingFace-Release):** `license: apache-2.0`,
  **`pipeline_tag: video-to-video`**, `library_name: diffusers`,
  `base_model: ByteDance-Seed/SeedVR2-7B` / `ByteDance-Seed/SeedVR2-3B`;
  Titel „ComfyUI-SeedVR2_VideoUpscaler" — offizielles ComfyUI-Release von
  [SeedVR2](https://github.com/ByteDance-Seed/SeedVR) für „high-quality video
  and image upscaling", Standalone-CLI, Multi-GPU, ROCm-Fixes (2025-11).
- **Architektur:** 7B-Diffusion-Transformer (DiT) + EMA-VAE für Video-Latents,
  temporale Video-Aufwertung (2K→4K), Sharp-Variante. Kein Audio-Ein-/Ausgang,
  keine Sample-Rate, kein Audiosignalpfad.

## 2. Domänen-Einordnung (normativ)

- SeedVR2 ist ein **Video**-Restaurierungs-/Upscaling-Modell
  (ByteDance, CVPR 2025 „SeedVR2: Harnessing Diffusion Transformers for
  Stronger Video Restorers"). Die Trainingsdomäne ist Video, nicht Musik,
  nicht Sprache (§III.11 (copilot-instructions.md): „Sprache muss Gesang sein"
  — Video ist gar kein Audio).
- Für den **Wohlklang des menschlichen Gehörs bei Musik** existiert kein
  Anknüpfungspunkt: Der Signalpfad (Separation, Pitch, Gesang, Inpainting,
  Deklipper, Denoiser) ist Audio (C, N). Ein Video-Upscaler kann weder
  Maskierungsschwellen noch Audibility bedienen; die Zielformel
  (Defekte unter Maskierungsschwelle − 6 dB, Musik unangetastet) ist für ihn
  leer. Jede Einbindung wäre ein Verstoß gegen §V7 (Workaround-Verbot) und
  die ML-Domänen-Registry-Disziplin (der „die meisten Modelle sind Sprache"-
  Fehlschluss gilt spiegelbildlich auch für Video).
- 32 GB Modellgewicht für eine Nicht-Audio-Domäne widerspricht zusätzlich den
  Ressourcen-Budgets (Spec 07 §9).

## 3. Gate-Evidenz

Vor der Entfernung meldete `scripts/sota_deficit_gate.py` fail-closed:
- P1 `models/seedvr2`: keine Zeile in `.github/ML_MODEL_DOMAIN_REGISTRY.md`
  (Ungoverned-Path K4);
- P2 `models/seedvr2`: keine Zeile in `.github/ML_ARTIFACT_FINGERPRINTS.md`.

Nach der Entfernung: **Gate grün, keine Verstöße.** Kein Code, keine Spec,
keine Registry referenzierte seedvr2 (workspace-weiter Grep: 0 Treffer) —
die Entfernung war konsistenzneutral.

## 4. Entscheidung

| Punkt | Entscheidung | Begründung |
|---|---|---|
| Signalpfad-Einbindung | **nein** | Domäne Video, kein Audio-Nutzen, §III.11/§V7 |
| Spec-/Vorgaben-Einbindung | **nein** | kein SOTA-2026-Audio-Kandidat (R-1…R-7 betreffen Audio) |
| Artefakt im Repo | **entfernt** | Ungoverned-Path; User-Direktive „Verwerfe SeedVR2" |

**Verbleib:** Das Artefakt wurde vollständig aus `models/` entfernt
(2026-12-16). Für eine eventuelle spätere Video-Nebennutzung (außerhalb des
Audio-Signalpfads, z. B. Musikvideo-Upscaling als separates Werkzeug) wäre ein
eigenes, externes Vorhaben mit eigener Domänen-/Lizenz-Prüfung nötig — kein
Aurik-Signalpfad-Bezug.

**Normanker:** §III.11 (copilot-instructions.md), §III.13
(copilot-instructions.md), §V7 (copilot-instructions.md),
`.github/ML_MODEL_DOMAIN_REGISTRY.md`, Spec 07 §9.
