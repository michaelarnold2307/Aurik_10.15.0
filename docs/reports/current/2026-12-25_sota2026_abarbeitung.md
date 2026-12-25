# SOTA-2026-Abarbeitungsreihenfolge — kanonische Reihenfolge (User-Auftrag 2026-12-25)

> Ziel: alle offenen Register-Zeilen, Paritäts-Lücken und Bug-Befunde in der
> für Aurik richtigen Reihenfolge auf SOTA 2026 heben.
> Reihenfolge-Regeln (normativ): Zielformel-Priorität (Schadensfreiheit →
> Hörbarkeits-Reduktion → Ordnungs-Konformität → Wohlklang), §G15 System-
> Kohärenz (Wurzel vor Symptom), §V7 (keine Workarounds), Geräte-Regel
> (GPU je Vorgang, CPU als Stall-Fallback), §4-Hör-Gate = menschlich/fail-closed.
> Status-Legende: [x] erledigt · [~] läuft · [ ] offen.

## Stufe 0 — Laufende Vorgänge (nicht unterbrechen)

- [~] Volltitel-Sweep 13/13 auf GPU (`--geraet gpu`, D-K3-187) — Wachhund aktiv.
- [x] ML-Modell-Release: Upload mit kanonischen Namen + Vollständigkeits-
  Validierung (102/102 im Release `models-10.2.0`) — Commit manifest.json +
  release_upload_models.sh (Namensfix: #label ≠ Asset-Name).

## Stufe 1 — Schadensfreiheit: kritische Bug-Fixes (code-only, sofort, kein §4)

1. [ ] **P0-3 request_cancel tötet den Pipeline-Worker** (`Aurik10/ipc/pipeline_process.py`):
   Cancel-Kommando im Worker implementieren, unbekannte `_command`-Dicts verwerfen.
2. [ ] **P0-1 Denker-Parallelität im Batch** (`batch_processor.py`, `denker/aurik_denker.py`):
   Prozessweiter Reentrancy-Lock in `denke()`/`restauriere()` (try-acquire, §V6-Warnung);
   Batch-Dienstprogramm serialisiert.
3. [ ] **P0-2 GUI Batch ∥ KMV-Thread** (`Aurik10/ui/modern_window.py`,
   `ml_refinement_thread.py`): KMV erst bei leerer Batch-Queue oder über den
   Pipeline-Prozess; derselbe Reentrancy-Lock schützt zusätzlich.
   → Je Fix: Pins in `tests/`, Commit mit Gates (SKIP wohlklang-system-gate/snyk).

## Stufe 2 — §V5/§V6/Numerik-Restbestände (mittel, code-only)

4. [ ] song_strategy_cache: Fingerprint `np.clip` + Indizes nach Padding (DSP-B4).
5. [ ] lyrics_aligner: Whisper-PCM16 `np.clip` (DSP-B6).
6. [ ] evaluation_system: A/B-Export über Dither-Kern statt `astype("<i2")` (DSP-B5).
7. [ ] phase_41: 2-D-Zweig `axis=-1` (DSP-B3).
8. [ ] §V6-Logging-Pass (20 except-pass-Stellen) + MultiObjectiveOptimizer-Seed.
9. [ ] CLI-Positional-Fallback (Skripte-B12) + calibrate_mushra argv (B11) +
    atomare Writes/encoding (B13/B14) + `os.system`→`subprocess` (B1/B7) +
    Seeds in 4 Generatoren (B8/B9) + `run_aurik.bat` (B6) + FAD-Gate echt (B16) +
    Bridge-Umgehung Debug-CLI (B15).
   → Gebündelt in wenige Commits (je Bereich + Tests).

## Stufe 3 — Doku-/Register-Konsistenz (code-frei)

10. [ ] 46 Bug-Befunde (Reports `.kun/research/2026-12-24_bugs_*.md`) ins
    Defizit-Register buchen + committen; D-K4-18 (25 Infra-Module) namentlich
    im Register verankern; Handover nachziehen.

## Stufe 4 — Daten-/Trainings-abhängige Wellen (GPU-Fenster, nach SWEEP_ENDE)

11. [ ] klassen_paare-Regeneration (D-K3-183: zeitversetzte Witness-Paare beheben)
    → Witness-Neutrainings (20 Klassen).
12. [ ] SOTA-2026 W1: Pitch/Kammfilter-Checkpoints + DRT-Zyklus.
13. [ ] SOTA-2026 W2: Dynamik/Lautheit-Checkpoint + DRT-Zyklus.
14. [ ] Denoise: Witness-Kopf musik_mos (Paritäts-Lücke Denoise).
15. [ ] Declip: DRT-8 n≥10 gegen Bestands-Pipeline (nach Sweep-Green).
16. [ ] Studio-2026-Ablation D-K3-110 (Schritt 0: Materialpaket, `ablate_studio2026.py`).
17. [ ] UTMOS-F8: DRT-Gate r=0,137 — Verbesserung oder §4-Entscheid (menschlich).

## Stufe 5 — Mess-/Gate-Nachweise mit Bestandskandidaten (je Vorgang)

18. [ ] Declick: Kanalsatz-A/B-Wiederholung (12-Kanal) → §4.
19. [ ] DRT-8-Zyklen für die übrigen Paritäts-Lücken (Dehum, Wow/Flutter, Stereo,
    Dropout, HF/BW, Pitch, Dynamik, Kammfilter, Lautheit) mit vorhandenen Köpfen.
20. [ ] D-K4-17: Wirkungsnachweise der 11 Phasen (Messkampagne je Phase).

## Stufe 6 — §4-Hör-Gate (menschlich — ich bereite maximal vor)

21. [ ] 16 Witness-Flags (D-K3-114…148) + D-K4-19 (`use_clean_region_freeze`) +
    D-K4-1 (Declipper) + W4-Flags (phase14-Deckel, ANT-A): §4-Pakete rendern,
    pegel-gematcht (Lehre aus D-K3-151/154), Runbooks bereit.
22. [ ] D-K4-9: Hörpanel/Proxy-Kalibrierung (BS.1534-3-konformes MUSHRA-Design).
23. [ ] Bedienung/Echtzeit: 4-s-Fast-Ziel (§2.46h) nach Hör-Freigabe.
