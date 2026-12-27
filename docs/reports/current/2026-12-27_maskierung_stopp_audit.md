# D-K4-21a: Maskierungs-Stopp-Kriterium Audit

**Ziel:** Zielformel: Defekte unter die Maskierungsschwelle -6 dB
**Module gesamt:** 31
**Maske genutzt:** 0
**Maske fehlt:** 31

## Ergebnisse

| Modul | Maske | Stopp | Zeilen |
|---|---|---|---|
| `backend/core/dsp/declick_core.py` | ❌ | ✅ |  |
| `backend/core/dsp/declip_core.py` | ❌ | ❌ |  |
| `backend/core/dsp/denoise_core.py` | ❌ | ❌ |  |
| `backend/core/dsp/dehum_core.py` | ❌ | ❌ |  |
| `backend/core/dsp/derust_core.py` | ❌ | ❌ |  |
| `backend/core/dsp/dewow_core.py` | ❌ | ❌ |  |
| `backend/core/dsp/decrackle_core.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_01_declick.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_02_declip.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_03_denoise.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_04_eq_correction.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_05_stereo_imbalance.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_06_frequency_restoration.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_07_harmonic_restoration.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_08_dynamic_restoration.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_09_spectral_repair.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_10_dropout_repair.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_11_tape_repair.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_12_vinyl_repair.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_13_compression_artifacts.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_14_distortion_repair.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_15_stereo_balance.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_16_final_eq.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_17_loudness.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_18_stereo_widening.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_19_de_esser.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_20_exciter.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_21_exciter.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_22_tape_saturation.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_23_spectral_repair.py` | ❌ | ❌ |  |
| `backend/core/dsp/phase_24_dropout_repair.py` | ❌ | ❌ |  |

**Ergebnis:** ⚠️ 31 Gate(s) ohne Maskierungs-Stopp-Kriterium.

Diese Gates nutzen einen absoluten Pegel statt der Maskierungsschwelle.
Zielformel (copilot-instructions.md): Defekte unter die Maskierungsschwelle -6 dB.
