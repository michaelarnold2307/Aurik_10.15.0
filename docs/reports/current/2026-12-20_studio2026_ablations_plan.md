# Studio-2026-Ablations-Plan — Beleg für die vierte Säule (klanglicher Boost) — 2026-12-20

**Anlass (User-Entscheid):** Der Modus „Studio 2026" (klanglicher Boost, „wie 2026
neu im Profi-Studio aufgenommen") existiert architektonisch (§v10.70,
STUDIO_ONLY-Phasen, QualityMode.MAXIMUM, Modus-Trennung im Rescheduler) — aber
seine drei Boost-Phasen haben **keinen Wohlklang-Beitrags-Beleg**: kein
gemessenes Goal-Delta je Phase einzeln + kombiniert auf unbekannten Titeln.
D-K3-110-Modus B deckte nur die Restoration-Phasen ab. Diese Maßnahme schließt
die Lücke nach demselben Muster wie die Declip-Trigger-Kette (Material →
Messung → Preflight → §4-Hör-Instanz).

## 1. Ziel

Jede der drei STUDIO_ONLY-Phasen trägt einen gemessenen Wohlklang-Beitrags-Beleg
(positiv/neutral/begründet entfernt) und die Kombination wird hör-validiert —
auf **unbekannten** Titeln, nicht auf Sweep-/Declip-Material.

## 2. Umsetzungs-Schritt 0 — Ablations-Schalter verifizieren (nicht erfinden)

Die drei Phasen laufen nur im Modus `studio_2026`; die Ablation braucht je Phase
einen **Prozess-lokalen Deaktivierungs-Schalter** analog Modus B
(„Prozess-lokale Einzel-Phasen-Deaktivierung im Plan, research-only"). Beim
Umsetzen die tatsächliche Mechanik ermitteln (Phasen-Skip im Plan / Modus-Flag
`studio_2026` + Phase-Set) — keine Flag-Namen raten.

## 3. Materialpaket (nach Sweep-Ende, CPU frei)

- n ≥ 6 **unbekannte** Titel (saubere Quellen, NICHT Sweep-Korpus, NICHT
  Declip-Paket — der Validierungs-Anspruch gilt unbekannten Songs).
- mono/stereo 48 kHz, Gesundheits-Check Exit 0 (Peak ≤ 0,99, keine
  Zerstörungs-Signatur), Manifest mit SHA (Muster:
  `paket_manifest_20261220_severe_f32.json`).

## 4. Ablations-Matrix (je Titel)

| Lauf | Inhalt |
| --- | --- |
| A0 | Studio 2026 voll (alle 3 Boost-Phasen) |
| A1/A2/A3 | je ohne phase_21 / phase_35 / phase_42 |
| A4/A5/A6 | nur phase_21 / nur phase_35 / nur phase_42 |
| R0 | Restoration-Baseline (Kontrast: Boost vs. Restauration) |

- Metriken: Goal-Deltas (19 Dimensionen, analog `wohlklang_modul_audit.py`),
  HPI/AFG/Dynamik (EBU R128 Loudness Range), Never-worsen gegen Eingang.
- Erfolgskriterium: jede Boost-Phase trägt positives Δ in ≥ 1 Klangdimension
  UND 0 Verletzungen / 0 Rollbacks — sonst begründet entfernt lassen.

## 5. Preflight vor der Hör-Sitzung

- Stimulus-Legalität (Peak ≤ 0,99, Crest ≥ 2,0, keine Zerstörungs-Signatur) und
  LUFS-Pegelabgleich für blinde Paare (Muster: `pruefe_stimuli_gesundheit`).

## 6. §4-A/B + Sign-off

- Gebundene blinde Paare (z. B. R0 vs. A0 sowie A0 vs. A1…A3), n ≥ 6 Paare,
  Hörordnungs-Sign-off. **Kein** Modus-/Flag-Flip ohne Verdikt.

## 7. Reihenfolge und harte Regeln

1. Nach SWEEP_ENDE + Wohlklang-Gate (CPU frei).
2. GPU nur, falls für die Render nötig; keine Hörpaar-Erzeugung parallel zu
   GPU-Training (harte Regel), Preflight vor jedem teuren Lauf
   (`scripts/declip_trigger_preflight.py`-Muster).

**Beleg-Ziel:** `docs/reports/current/2026-12-XX_studio2026_ablations_erstbeleg.jsonl`
+ §4-Verdikt-Buchung in D-K3-110.
