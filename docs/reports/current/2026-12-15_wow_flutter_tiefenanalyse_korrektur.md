# Wow/Flutter-Tiefenanalyse: KORREKTUR 2026-12-15 (zu 2026-12-15_wow_flutter_tiefenanalyse.md)

Die erste Fassung stufte WF-V2 als „nicht implementiert" ein — falsch; die
Doku (PHASE_SOTA_GAP_ANALYSE.md) hinkt dem Code hinterher. Verifiziert am
Ist-Code:

## Verifizierter Ist-Zustand

| Stufe | Komponente | Status |
| --- | --- | --- |
| WF-V1 | `backend/core/dsp/bandlimited_resampler.py::bandlimited_warp` — bandbegrenztes Fenster-Sinc-Resampling statt np.interp (Fallback §V6) | ✅ implementiert + aktiv (phase_12 Z. 4715–4728) |
| WF-V2 | `backend/core/dsp/warp_estimator.py::spectral_warp_estimate` + `consensus_warp` — F0-unabhängige harmonische Spektralkorrelations-Warp-Schätzung (Capstan-Prinzip); Versorgung im Zero-Consensus-Fall + Konsens-Verfeinerung; Amplituden-Gate ±2 %, Wow-Band-Dominanz (<4 Hz) ≥ 0,6, Qualitäts-Gate median ≥ 0,55 | ✅ implementiert + aktiv (`_spectral_warp_supply_or_consensus`, Z. 4543 ff.) |
| WF-V3 | `warp_kalman.kalman_smooth_warp` — Kalman-Glättung der Warp-Trajektorie | ✅ implementiert + aktiv (Z. 4692–4699) |
| WF-V4 | neuronaler Warp-Schätzer (2025/26-Checkpoint) mit Never-worsen-Gate | ❌ offen (nach Metriken-Verdrahtung D-K3-83 einordnen) |
| WF-Cassette | Scrape-Flutter-Restpfad | teilweise (Reasoner-Routing vorhanden) |

## Der eigentliche Wow-Hebel: veraltete Witness-Checkpoints

- `models/klassen_koepfe/witness_wow_best.pt` → **21.11. 02:04**
- `models/witness_wow/witness.pt` → **19.11. 03:47**
- `scripts/train_witness_kopf.py` (Clean-Ziel: L1(out, clean) + BCE(Witness(out), 0);
  Ausrichtungs-Vertrag D-K3-183; Stimuli-Gesundheits-Gate) → **Stand 14.12.**

Die deployten Köpfe sind ~4 Wochen älter als der Trainingsstand — die
Kanal-Probe 2026-12-14 (Dropout in 13/17 Kanälen, wow E-Ratio 0,104) ist damit
erklärbar: veraltete Gewichte, nicht ein falsches Trainingsziel. Der
Clean-Ziel-Trainer ist die Grundlage des Retrains.

## Bereinigte Reihenfolge (Umsetzung)

1. ~~WF-V2~~ — entfällt (bereits SOTA-verdrahtet); Doku-Gap in
   PHASE_SOTA_GAP_ANALYSE.md nachziehen (separater Doku-Commit).
2. **Witness-Retrain aller 17 Köpfe** mit dem aktuellen Trainer
   (Clean-Ziel + D-K3-183-Ausrichtung) auf der freien GPU — ersetzt die
   veralteten Checkpoints; Energie-Plausibilitäts-Guard bleibt als permanenter
   Verifikator aktiv.
3. **WF-V4** — neuronaler Warp-Schätzer nach der Metriken-Verdrahtung
   (D-K3-83), mit §4-Hörbeleg.
