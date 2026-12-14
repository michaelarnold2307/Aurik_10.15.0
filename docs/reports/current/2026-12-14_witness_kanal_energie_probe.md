# Witness-Kanal-Energie-Probe 2026-12-14 — Dropout-Verdacht in 13 von 17 Kanälen

**Anlass:** groove_echo-Hörsitzung 5bdf8dd63b67 (0:6 gegen den Kandidaten);
Messung: die Reparatur senkte die Regions-Energie auf 6 % (−24 dB). Diese
Probe prüft ALLE 17 Witness-Kanal-Module auf dasselbe Dropout-Muster.

**Verfahren:** Je Kanal bis zu 6 Detektor-validierte Region-Dateien
(`data/klassen_paare/<klasse>/`, deterministisch Seed 7), 48→44,1 kHz wie der
Produktions-Erzeuger, Pad auf 1 s (Trainings-Parität), Modul-Aufruf.
Messung: RMS-Verhältnis Reparatur/Eingang über den Nicht-Pad-Anteil
(`laenge_in`), Median; Peak-Verhältnis.

| Kanal | n | Trigger | E-Ratio | E<0,5 | Peak | Befund |
| --- | --- | --- | --- | --- | --- | --- |
| clicks | 6 | 3 | 0,022 | 3 | 0,03 | DROPOUT |
| compression_artifacts | 6 | 3 | 0,013 | 3 | 0,01 | DROPOUT |
| dropout_head_contact | 6 | 0 | — | — | — | kein Trigger (Stichprobe) |
| dropout_oxide | 6 | 2 | 0,012 | 2 | 0,01 | DROPOUT |
| dropouts | 6 | 6 | 0,742 | 0 | 1,03 | ok |
| dynamic_compression_excess | 6 | 6 | 0,057 | 6 | 0,24 | DROPOUT |
| groove_echo | 6 | 0 | (0,063 gemessen 2026-12-14) | — | — | DROPOUT (Einzelmessung) |
| hum | 6 | 6 | 0,137 | 6 | 0,10 | DROPOUT |
| jitter_artifacts | 6 | 1 | 0,007 | 1 | 0,00 | DROPOUT |
| phase_rotation | 6 | 0 | — | — | — | kein Trigger (Stichprobe) |
| sibilance | 6 | 6 | 0,122 | 6 | 0,49 | DROPOUT |
| sticky_shed_residue | 6 | 6 | 0,005 | 6 | 0,00 | DROPOUT |
| tape_head_clog | 6 | 6 | 0,006 | 6 | 0,01 | DROPOUT |
| tape_head_level_dip | 6 | 6 | 0,634 | 0 | 1,35 | grenzwertig (Dip-Anhebung, legitim) |
| tape_splice_artifact | 6 | 5 | 0,072 | 5 | 0,04 | DROPOUT |
| transport_bump | 6 | 6 | 0,045 | 6 | 0,15 | DROPOUT |
| wow | 6 | 6 | 0,104 | 6 | 0,05 | DROPOUT |

**Befund:** 13 von 17 Kanälen löschen die Trigger-Region auf 0,5–14 % der
Eingangs-Energie (−17 bis −46 dB). Die trainierten Köpfe geben für die
Region nahezu Stille aus — ein hörbarer Musik-Aussetzer. Die maschinellen
Gates (Witness-P-Never-worsen) sahen das nicht, weil eine stille Region
metrisch „sauber" wirkt.

**Korrektur (umgesetzt 2026-12-14):** Energie-Plausibilitäts-Guard
(`backend/core/dsp/witness_detektor.py::energie_plausibel`) in ALLE 17
Kanal-Module verdrahtet: Reparaturen mit > 6 dB Energie-Loch im
Nicht-Pad-Anteil werden verworfen (None = Eingang bleibt). Parity-Tests
aktualisiert (106 Witness-Tests grün).

**Folge:** Die betroffenen Kanäle liefern mit dem Guard keine Hörpaare mehr
(fail-closed, Flag bleibt AUS). Nächster Schritt für echte Reparatur-Qualität:
Retrain der Köpfe mit energie-erhaltendem Ziel (GPU, nach Welle 2 eingeplant);
bis dahin deaktiviert der Guard strukturell jede Dropout-Reparatur.
