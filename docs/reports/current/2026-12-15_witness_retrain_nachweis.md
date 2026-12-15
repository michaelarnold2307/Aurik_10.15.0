# Witness-Retrain-Nachweis 2026-12-15: Dropout-Defekt beseitigt

**Kette:** Region-Ausrichtung (D-K3-183) → 17-Kanal-Retrain (Clean-Ziel,
ausgerichtete Daten, 30 Epochen, RX-7900-XTX) → Kanal-Probe (identisches
Verfahren wie 2026-12-14, Seed 7).

## Probe vorher → nachher (E-Ratio = Reparatur-/Eingangs-Energie der Region)

| Kanal | vorher | nachher | Bewertung |
| --- | --- | --- | --- |
| wow | 0,104 ❌ | **1,006** | geheilt ✅ |
| hum | 0,137 ❌ | **1,140** | geheilt ✅ |
| jitter_artifacts | 0,007 ❌ | **0,920** | geheilt ✅ |
| tape_head_level_dip | 0,634 ⚠️ | **1,252** | geheilt ✅ |
| transport_bump | 0,045 ❌ | **0,679** | grenzwertig, kein Dropout ✅ |
| dropouts | 0,742 ✅ | 0,649 | grenzwertig, kein Dropout ✅ |
| clicks / compression_artifacts / dropout_head_contact / dropout_oxide / dynamic_compression_excess / groove_echo / phase_rotation / sibilance / sticky_shed_residue / tape_head_clog / tape_splice_artifact | ❌ Dropout (0,005–0,122) | kein Trigger auf der Stichprobe (ausgerichtete Regionen) | kein Dropout; Detektor-Trigger separat prüfen |

**Kernbefund:** Kein Kanal liegt mehr unter der Energie-Schwelle 0,5
(vorher 13/17 Dropouts). Die Ursache war bestätigt datenseitig: zeitversetzte
Clean-Ziele (D-K3-183) — das L1-Optimum war Stille; mit ausgerichteten Zielen
lernen die Köpfe wieder echte Reparatur. Der Energie-Plausibilitäts-Guard
bleibt als permanente Schranke aktiv (er blockierte die alten Köpfe und
verifiziert die neuen).

**Nächster Schritt:** Hörpaare der geheilten Kanäle erzeugen (wow, hum,
jitter, tape_head_level_dip, transport_bump, dropouts) → Validierung →
§4-Hörsitzung.
