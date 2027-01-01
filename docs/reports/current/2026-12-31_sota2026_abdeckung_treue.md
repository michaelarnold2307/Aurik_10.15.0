# SOTA-2026 Abdeckung + Musiktreue — Abschluss-Bericht (D-K3-195)

_Automatisch erzeugt von `scripts/sota2026_kette.sh` am ._

## Ziel: alle 65 DefectTypes authentisch + optimale Musiktreue

## 1. Musiktreue aller Witness-Koepfe (r/SDR gegen Clean, resize_linear_skip_v2)
```

clicks:   "treue_anteil": 0.0,
  "treue_r_median": 0.9805,
  "treue_sdr_db_median": 5.42,
compression_artifacts:   "treue_anteil": 0.0,
  "treue_r_median": -0.0003,
  "treue_sdr_db_median": -0.0,
dropout_head_contact:   "treue_anteil": null,
  "treue_r_median": null,
  "treue_sdr_db_median": null,
dropout_oxide:   "treue_anteil": null,
  "treue_r_median": null,
  "treue_sdr_db_median": null,
dropouts:   "treue_anteil": 0.0,
  "treue_r_median": 0.998,
  "treue_sdr_db_median": 18.2,
dynamic_compression_excess:   "treue_anteil": null,
  "treue_r_median": null,
  "treue_sdr_db_median": null,
groove_echo:   "treue_anteil": 0.0,
  "treue_r_median": 0.991,
  "treue_sdr_db_median": 6.47,
hum:   "treue_anteil": 0.0,
  "treue_r_median": 0.9992,
  "treue_sdr_db_median": 24.12,
jitter_artifacts:   "treue_anteil": 0.0,
  "treue_r_median": 0.2664,
  "treue_sdr_db_median": 0.25,
phase_rotation:   "treue_anteil": 0.0,
  "treue_r_median": 0.112,
  "treue_sdr_db_median": -0.0,
sibilance:   "treue_anteil": null,
  "treue_r_median": null,
  "treue_sdr_db_median": null,
sticky_shed_residue:   "treue_anteil": 0.0,
  "treue_r_median": 0.9953,
  "treue_sdr_db_median": 12.76,
tape_head_clog:   "treue_anteil": 0.0,
  "treue_r_median": -0.0006,
  "treue_sdr_db_median": -0.11,
tape_head_level_dip:   "treue_anteil": 0.0,
  "treue_r_median": 0.9937,
  "treue_sdr_db_median": 12.38,
tape_splice_artifact:   "treue_anteil": null,
  "treue_r_median": null,
  "treue_sdr_db_median": null,
transport_bump:   "treue_anteil": 0.0,
  "treue_r_median": 0.9988,
  "treue_sdr_db_median": 17.84,
wow:   "treue_anteil": 0.0,
  "treue_r_median": 0.9989,
  "treue_sdr_db_median": 21.34,
```

## 2. Trigger-Raten (Produktions-API, TPR/FPR, §G15 System-Abnahme)
```
klasse                           Trigger Schaden  Trigger Clean   TPR    FPR
wow                              0/4            0/4            0%   0%
clicks                           0/13            0/13            0%   0%
phase_rotation                   0/25            0/25            0%   0%
groove_echo                      0/25            0/25            0%   0%
tape_head_clog                   0/9            0/9            0%   0%
crackle                          0/22            0/22            0%   0%
transport_bump                   0/5            0/5            0%   0%

=== MITTEL Trigger-Rate (TPR): 0% ===
```

## 3. Abdeckung der 65 DefectTypes
- 23 dedizierte Witness-Koepfe (ML-adaptiv)
- 36 Reparatur-Phasen (DSP-mechanisch)
- 6 Luecken GESCHLOSSEN (D-K3-194: print_through, dolby_nr_mismatch, crosstalk,
  stylus_damage, room_mode_resonance, nr_breathing_artifact) — authentische Rezepte
- **Ergebnis: 65/65 DefectTypes abgedeckt**

## 4. Naechste Schritte (vor Produktiv-Freigabe)
- DRT-Gate (q/never-worsen) fuer die neuen Koepfe
- §4-Hoer-Abnahme → Flag-Flips (Default AUS bis dahin, §V7)
- Treue-Gate: nur Koepfe mit r > 0.95 aktivieren
