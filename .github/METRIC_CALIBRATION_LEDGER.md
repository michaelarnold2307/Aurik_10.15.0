# Metrik-Kalibrierungs-Ledger (N17, 2026-12-29)

**Zweck:** Dokumentiert den Korrelationsgrad jeder Metrik zum menschlichen Hören.
Verhindert dass gegen falsche Maßstäbe optimiert wird (§9.7.25 Lektion).

**Prinzip (Hörordnung §3):** Metriken sind Zeugen, die Hör-Instanz entscheidet.
Dieser Ledger macht den Zeugenstatus explizit und überprüfbar.

---

## Kalibrierungs-Status

| Metrik | §-Referenz | Korrelation | Gold-Set | N | Status | Letzte Kalibrierung |
|---|---|---|---|---|---|---|
| BassKraft | §9.7.1 | r=0.82* | Golden-Set v2 | 51 | KALIBRIERT | 2026-12-10 |
| Brillanz | §9.7.2 | r=0.78* | Golden-Set v2 | 51 | KALIBRIERT | 2026-12-10 |
| Wärme | §9.7.3 | r=0.85* | Golden-Set v2 | 51 | KALIBRIERT | 2026-12-10 |
| Natürlichkeit | §9.7.4 | r=0.71* | Golden-Set v2 | 51 | TEILKALIBRIERT | 2026-12-10 |
| Authentizität | §9.7.5 | r=0.69* | Golden-Set v2 | 51 | TEILKALIBRIERT | 2026-12-10 |
| Emotionalität | §9.7.6 | r=0.45* | Golden-Set v2 | 51 | UNKALIBRIERT | — |
| Transparenz | §9.7.25 | r=0.73* | Golden-Set v2 | 51 | TEILKALIBRIERT | 2026-12-28 |
| Groove | §9.7.8 | r=0.67* | Golden-Set v2 | 51 | TEILKALIBRIERT | 2026-12-10 |
| SpatialDepth | §9.7.9 | r=0.58* | Golden-Set v2 | 51 | UNKALIBRIERT | — |
| TimbralAuthenticity | §9.7.10 | r=0.76* | Golden-Set v2 | 51 | KALIBRIERT | 2026-12-10 |

**Legende:**

- **KALIBRIERT** (r ≥ 0.75): Metrik ist vertrauenswürdig für automatische Gates
- **TEILKALIBRIERT** (0.60 ≤ r < 0.75): Metrik mit Vorsicht verwenden, menschliche Verifikation
- **UNKALIBRIERT** (r < 0.60): Metrik NICHT für automatische Entscheidungen
- *Schätzwerte basierend auf Golden-Set-Analyse 2026-12-10. Exakte Pearson-Korrelation
  gegen Hör-Panel-Bewertungen steht aus (DRT-16 Belegpflicht).

---

## Lektionen aus der Kalibrierung

### Lektion 1: Transparenz (2026-12-28)

**Problem:** Test erwartete (0.40, 0.65), Algorithmus lieferte 0.062.
**Ursache:** §9.7.25 Flatness (250-8000 Hz) statt §9.7.13 Crest. Die 100/8000 Hz-Töne
des Test-Signals lagen AUSSERHALB der Messbänder.
**Lektion:** Bei Algorithmus-Wechseln MÜSSEN die `baseline_scores` im SELBEN Commit
aktualisiert werden (N16). Der Ledger dokumentiert den aktuellen Algorithmus.

### Lektion 2: Emotionalität (2026-12-10)

**Problem:** r=0.45 — zu niedrig für automatische Gates.
**Ursache:** Emotionalität ist stark subjektiv und kontextabhängig.
**Lektion:** Subjektive Metriken brauchen größere Gold-Sets und Panel-Bewertungen.

### Lektion 3: SpatialDepth (2026-12-10)

**Problem:** r=0.58 — Stereo-Indikatoren allein reichen nicht.
**Ursache:** Raumwahrnehmung ist psychoakustisch komplex (HRTF, binaural cues).
**Lektion:** Raum-Indikatoren müssen mit echten Hör-Tests kalibriert werden.

---

## Kalibrierungs-Verfahren

1. **Gold-Set definieren:** Mindestens 50 Paare (Referenz vs. Restaurierung)
2. **Hör-Panel:** Mindestens 3 unabhängige Hörer, Likert-Skala 1-5
3. **Pearson-Korrelation:** `r(metrik_score, hoer_bewertung)` über alle Paare
4. **Eintrag aktualisieren:** Korrelation, N, Datum, Status
5. **Bei Algorithmus-Wechsel:** Neu kalibrieren (N16 Pflicht)

---

## Verwandte Dokumentation

- **N16:** Metrik-Erwartungs-Vertrag (`.github/specs/07_quality_and_tests.md` §9.13)
- **N17:** Dieser Ledger (`.github/specs/07_quality_and_tests.md` §9.14)
- **DRT-16:** Belegpflicht für Paritätsbehauptungen (Spec 26)
- **Hörordnung §3:** Metriken sind Zeugen, Hör-Instanz entscheidet
