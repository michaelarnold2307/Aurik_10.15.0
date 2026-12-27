# D-K4-21a: Maskierungs-Stopp-Kriterium Audit

**Ziel:** Zielformel: Defekte unter die Maskierungsschwelle -6 dB
**Module gesamt:** 23
**Maske genutzt:** 23
**Maske fehlt:** 0

## Ergebnisse

| Modul | Maske | Stopp | Zeilen |
|---|---|---|---|
| `backend/core/dsp/declick_core.py` | ✅ | ✅ | 44, 45, 46 |
| `backend/core/dsp/automatic_declicker.py` | ✅ | ✅ | 28, 29, 30 |
| `backend/core/dsp/automatic_declipper.py` | ✅ | ✅ | 18, 19, 20 |
| `backend/core/dsp/sota_denoiser.py` | ✅ | ✅ | 54, 55, 56 |
| `backend/core/dsp/automatic_declicker_multiband.py` | ✅ | ✅ | 19, 20, 21 |
| `backend/core/dsp/automatic_decrackler.py` | ✅ | ✅ | 21, 22, 23 |
| `backend/core/dsp/automatic_dehum.py` | ✅ | ✅ | 15, 16, 17 |
| `backend/core/dsp/automatic_denoiser.py` | ✅ | ✅ | 12, 13, 14 |
| `backend/core/dsp/aspade_declipper.py` | ✅ | ✅ | 47, 48, 308 |
| `backend/core/dsp/sparse_declipper.py` | ✅ | ✅ | 18, 19, 41 |
| `backend/core/dsp/tf_gridnet_denoiser.py` | ✅ | ✅ | 45, 46 |
| `backend/core/dsp/musik_declip_kopf.py` | ✅ | ✅ | 27, 28, 148 |
| `backend/core/dsp/audibility_targets.py` | ✅ | ✅ | 17, 43, 44 |
| `backend/core/dsp/declipper.py` | ✅ | ✅ | 13, 14 |
| `backend/core/dsp/cd_error_correction.py` | ✅ | ✅ | 14, 15 |
| `backend/core/dsp/pre_echo_detector.py` | ✅ | ✅ | 27, 28, 70 |
| `backend/core/dsp/adaptive_janssen_iterative.py` | ✅ | ✅ | 12, 13, 104 |
| `backend/core/dsp/ultra_low_latency.py` | ✅ | ✅ | 28, 29, 297 |
| `backend/core/final_defect_pass.py` | ✅ | ✅ | 14, 15 |
| `backend/core/coordinated_repair.py` | ✅ | ✅ | 40, 41, 227 |
| `backend/core/cross_channel_repair.py` | ✅ | ✅ | 29, 30, 273 |
| `backend/core/defect_analysis.py` | ✅ | ✅ | 29, 30 |
| `backend/core/dsp/ab_delta.py` | ✅ | ✅ | 17, 18 |

**Ergebnis:** ✅ Alle Defekt-Gates nutzen die Maskierung als Stopp-Kriterium.
