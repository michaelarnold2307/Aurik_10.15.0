# Wow/Flutter: Tiefenanalyse SOTA 2026, Verdrahtung, Produktreife (2026-12-15)

Auftrag: lückenloser SOTA-2026-Abgleich für Wow/Flutter-Erkennung,
-Restaurierung und -Reparatur; Verdrahtung und Produktreife.

## 1. Erkennung — breit, mehrstufig, kürzlich gehärtet

| Ebene | Komponente | Zustand |
| --- | --- | --- |
| DefectScanner | `DefectType.WOW` (<0,5 Hz, Motorexzentrizität/Plattenteller), `FLUTTER` (0,5–200 Hz), `MULTIBAND_WOW_FLUTTER` (→ phase_12) | aktiv |
| Konsens | `defect_consensus_pipeline.py` `WOW_FLUTTER`-Kategorie + Maps (Z. 879–881) | aktiv |
| Reasoner | `causal_defect_reasoner.py` `scrape_flutter` → phase_12/phase_31 | aktiv |
| Fingerprint | `wow_flutter_index` als zeit-/pitch-sensitive Korrekturfamilie in `_execute_pipeline` | aktiv |
| Tonaler Pitch-Zweig | Flutter-Falschpositiv auf statisch-tonalem Material behoben (PHASE_SOTA_GAP Z. 247: „3/4 grün") | geschlossen |
| Witness | eigener ML-Detektor `models/witness_wow/witness.pt` (P>0,5-Trigger) | aktiv, Kanal-Reparatur derzeit guard-blockiert (s. 4) |

## 2. Reparatur (phase_12_wow_flutter_fix.py, „Professional Wow & Flutter v2.0")

Verifiziert implementiert und verdrahtet:

- **Pitch-Schätzung:** pYIN (Mauch & Dixon 2014, multi-resolution, 50 ms/75 % Overlap,
  Subharmonic-Rejection, Glättung α=0,7) + **CREPE-Hybrid (18 Verdrahtungsstellen)**;
  YIN nur Legacy-Fallback.
- **Trennung:** Wow (<4 Hz) / Flutter (4–100 Hz) per Bandfilter.
- **Korrektur:** Phasen-Vocoder-Time-Stretch (STFT Hann 2048, 75 % Overlap,
  Phase-Unwrapping, IF-Schätzung, OLA; Laroche/Dolson, Driedger/Müller) mit
  Formant-Erhalt, Harmonic-Locking, Transienten-Erhalt.
- **WF-V1:** Resampling-Pfad. **WF-V3:** Kalman-Glättung der Stretch-Trajektorie
  (`backend/core/dsp/warp_kalman.py`, Z. 4692–4699) — verifiziert.
- **Polyphonic Circuit-Breaker** + Musical-Modulation-Preservation (§G188/§G189:
  Kompensationsgrad 1,0 nur bei belastbarer Messung; geschlossener Regelkreis,
  Restfehler-Nachmessung; Tier-Multiplikator-Deckel 0,35–0,90 in der Pipeline).
- **Tests:** 6 dedizierte Dateien (hybrid, batched fit, sinusoidal wow fit,
  modulation preservation, spectral warp supply, perf-centroid-vectorized).

## 3. SOTA-2026-Abgleich

Repo-eigene Belege (`docs/PHASE_SOTA_GAP_ANALYSE.md`, `TIEFENANALYSE_SOTA_ABGLEICH.md`):

- Industrie-SOTA: **Celemony Capstan** (pitch-tracking-basiert, proprietär) —
  Aurik Phase 12 wird als **„Capstan-Klasse / Branchenniveau"** eingestuft,
  mit dem Zusatz „neuronale Forschung existiert kaum" (✅/⚠️).
- **Ehrlicher Gap (🟡):** Phase 12 deckt Pitch-Korrektur über Warp-Trajektorien ab;
  die **gemeinsame Pitch+Timing-Korrektur x(φ(t))** (Capstan-Prinzip,
  harmonische Spektralkorrelations-Warp-Schätzung = **WF-V2**) ist als
  Ausbaustufe geplant, **nicht implementiert**. **WF-V4** (neuronaler
  Warp-Schätzer 2025/26-Checkpoint mit Never-worsen-Gate) ebenfalls geplant,
  nicht implementiert. Die Gap-Analyse führt WF-V1→V2→V3 als **größten
  Einzelhebel** (Priorität 1) und WF-V4 + WF-Cassette (Scrape-Flutter) als
  Priorität 7.

## 4. Produktreife / Produktivität

- **Kern-Pfad produktiv:** phase_12 läuft im Restoration-Modus ohne Flag-Gate
  (kein `use_wow_flutter`-Default-OFF), mit Kalibrierungs-Deckeln und
  deterministischer Seed-Führung; Tests + Parity-Pins vorhanden.
- **Witness-wow-Kanal:** Flag `use_witness_kopf_wow = False` (Default AUS) —
  korrekt, denn die Kanal-Probe 2026-12-14 maß für den wow-Kopf ein
  Dropout-Verhalten (Regions-Energie auf 0,104 = −20 dB); seit dem
  Energie-Plausibilitäts-Guard liefert der Kanal keine Paare mehr
  (fail-closed). Retrain mit energie-erhaltendem Clean-Ziel ist die
  Voraussetzung für jede Aktivierung.

## 5. Lückenbilanz („lückenlos?" → Nein, aber belegt)

1. **WF-V2** (Capstan-Prinzip, gemeinsame Pitch+Timing-Warp) — größter
   registrierter Einzelhebel, nicht implementiert.
2. **WF-V4** (neuronaler Warp-Schätzer) — geplant, nicht implementiert.
3. **WF-Cassette / scrape_flutter-Vollabdeckung** — teilweise (Reasoner-Routing
   vorhanden, Ausbaustufe offen).
4. **Witness-wow-Reparatur** — Dropout-befundet, guard-blockiert, Retrain offen.

Empfehlung: (1) WF-V2 als nächsten DSP-Ausbau umsetzen (größter Hebel, keine
GPU nötig, Kalman-Infrastruktur vorhanden); (2) Witness-wow-Retrain in die
Witness-Retrain-Welle aufnehmen; (3) WF-V4 nach der Metriken-Verdrahtung
bewerten (metrik-vorgefiltert, §4-Hörbeleg Pflicht).
