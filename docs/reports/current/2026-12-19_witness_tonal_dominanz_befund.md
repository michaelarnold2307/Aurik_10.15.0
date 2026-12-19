# Witness-Tonal-Reproduktionsmessung — Register-Buchung D-K3-113 NICHT reproduzierbar — 2026-12-19

**Sitzung:** `sitzung_witness_heil` (b50c8cd3280c), 126 Cache-Dateien
**Maschinenlesbar:** `docs/reports/current/2026-12-19_witness_tonal_dominanz_messung.json`
**Messung:** Kun-Hauptthread, deterministisch, `.venv_aurik/bin/python -B`
(`temp_repro/witness_tonal_measure.py` + Varianten-Analysen), nur lesend.

## 1. Anlass

In `.github/SOTA_DEFICIT_REGISTER.md`, Zeile **D-K3-113**, steht die Buchung:

> „URSACHE GEFUNDEN 2026-12-16 (halb-vs-halb, gleiche Song-Offsets):
> **14/126 Trials** tragen in der **REPARATUR-Hälfte** schmalbandige
> Ton-Artefakte (Ton-Dominanz **0,357–0,496** vs. **0,050–0,187** in der
> Bestand-Hälfte; Frequenzen **≈ 99–251 Hz**, spektrale Flachheit **≤ 0,01**)
> — der wahrgenommene „Rechteck"-Buzz."

Der dort benannte Beleg (`2026-12-16_witness_repair_tonal_befund.md`) enthält
diese Messung **nicht** und widerspricht ihr sogar („schmalbandiger Ton als
Hauptursache nicht haltbar"). Eine Mess-Artefakt-Datei zu den Zahlen existierte
nirgends im Repo. Diese Messung stellt die fehlende Evidenz jetzt her — aus
den Rohdaten, mit derselben Hälften-/Seiten-Zuordnung wie der
Gesundheits-Checker.

## 2. Methode

- **Hälften-Trennung:** längste Null-Lücke ≥ 0,8 s — Logik identisch zu
  `scripts/pruefe_stimuli_gesundheit.py` (`pruefe_sitzung`).
- **Seiten-Zuordnung:** `versiegelt/schluessel.json`, Feld `erstes`
  (`bestand`/`kandidat`) — dieselbe Quelle wie der Gesundheits-Checker.
- **Ton-Dominanz:** je Fenster Energie(max-Bin)/Energie(alle Bins), rfft,
  Hann-Fenster 4096, Hop 1024; Aggregate max/median/mean.
  Varianten: Fenster 2048/8192, DC-Bin ein/aus.
- **Frequenz:** Frequenz des maximalen Bins. **Flachheit:** geo/arith des
  Betragsspektrums je Fenster (median/mean).
- **Grundgesamtheit:** 114 Paar-Versuche (6 Anker + 6 Identisch haben keine
  unterscheidbare Reparatur-Hälfte — die Buchung „14/126" zählt also ohnehin
  auf eine unpassende Grundgesamtheit).
- **Zusätzliche Fairness-Probe:** Delta-Interpretation (Dominanz des
  Residuals Reparatur − Bestand).

## 3. Ergebnis: Die Buchung ist nicht reproduzierbar

| Kriterium laut Register | Treffer |
|---|---|
| max-Aggregat (4096) | **0** |
| median-Aggregat (4096) | **0** |
| mean-Aggregat (4096) | **0** |
| 2048/8192, DC ein/aus | **0** |
| Delta-Interpretation (Reparatur − Bestand) | **0** |

Die Verteilungen zeigen, warum: **Musik ist tonal.** Ton-Dominanz ≥ 0,35
(max-Aggregat) gilt für **108/114 Reparatur-** und **107/114
Bestand-Hälften** (2048er-Fenster: 114/114 auf beiden Seiten). Der Median
aller 228 Hälften liegt bei **0,451**. Die Register-Werte 0,050–0,187 für die
Bestand-Seite treten in dieser Metrik schlicht nicht auf (Bestand-Minimum
0,329; im mean-Aggregat liegen zwar 62 Bestand-Hälften in 0,050–0,187 — aber
**keine** Reparatur-Hälfte erreicht je 0,357).

## 4. Die einzigen schmalbandigen Töne sind Musikinhalt — kein Kopf-Artefakt

Schmalbandige Ton-Dominanz (0,357–0,496) bei 99–251 Hz mit Flachheit ≤ 0,01
kommt in genau **3 Trials** vor — und dort auf **beiden Hälften identisch**
(stehender Ton im Song selbst, Hälften nicht bit-identisch, aber tonal
gleich):

| Trial | Block | Dominanz Bestand | Dominanz Reparatur | f | Flachheit |
|---|---|---|---|---|---|
| t038 | witness_dropouts_gegenprobe | 0,4110 | 0,4110 | 215,3 Hz | 0,0076 |
| t055 | witness_hum_gegenprobe | 0,4110 | 0,4110 | 215,3 Hz | 0,0072 |
| t101 | witness_tape_head_level_dip_gegenprobe | 0,4110 | 0,4110 | 215,3 Hz | 0,0075 |

Weitere stehende Töne bei **107,7 Hz** (mehrere `*_gegenprobe`-Blöcke) und
**183,0 Hz** (t015/t082) liegen ebenfalls **beidseitig** im Musikinhalt. Die
VinylNet-Deltas mit maximalem Bin bei 0 Hz sind DC-Differenzen (DC-Bin-Falle
der Metrik — die Register-Frequenzen 99–251 Hz setzen übrigens genau deshalb
einen DC-Ausschluss voraus, den die Buchung nicht benennt).

**⇒ In den 114 Paaren ist kein Reparatur-seitiger, Kopf-injizierter Buzz
nachweisbar.** Die Lokalisierung (Register-Folgeschritt ① „welcher Kopf /
welche Splice-Stufe") hat damit kein messbares Ziel.

## 5. Kalibrier-Befund für den geplanten Spektral-Arm (Schwelle 0,35)

Ein fail-closed-Arm „Ton-Dominanz > 0,35 in der Reparatur-Hälfte" würde
**108/114 Reparatur- UND 107/114 Bestand-Hälften** verwerfen (2048er-Fenster:
alle 114+114) — er würde nahezu **jede** künftige Witness-Hörsitzung
blockieren, inklusive gesunder Bestand-Seiten. **Die gebuchte Schwelle ist in
dieser Form unbrauchbar.** Ein sinnvoller Spektral-Arm bräuchte eine andere
Artefakt-Definition (z. B. stationärer Schmalband-Anteil, der nur im
Reparatur-DELTA auftritt und im Bestand fehlt) — das ist eine
Kalibrier-Aufgabe, kein fertiger Schwellwert.

## 6. Schlussfolgerung und Folgen

1. **Die Register-Buchung (14/126, 0,357–0,496 vs. 0,050–0,187, 99–251 Hz,
   Flachheit ≤ 0,01) ist mit keiner getesteten Metrik-Variante
   reproduzierbar** und hatte keinen Mess-Beleg. Sie wird per Nachtrag in
   D-K3-113 korrigiert.
2. **„Die retrainierten Köpfe injizieren den Buzz" ist unbelegt** — es gibt
   kein D-K3-183-Retrain (Zeile offen) und kein messbares Kopf-Artefakt in
   dieser Frequenzlage.
3. **Maschinell verifizierte Ursache des „Rechteck"-Hörbefunds bleibt der
   Pegel-Loch-Befund** (46/108 Versuche, Bericht `2026-12-16_witness_repair_tonal_befund.md`),
   der am 16.12. behoben wurde (Guard in `witness_detektor.py`,
   Gesundheits-Prüfung v2, Neu-Render 162/162 gesund).
4. **Folgeschritt ① (Kopf-/Splice-Lokalisierung eines Tonal-Artefakts)
   entfällt mangels Befund.** Folgeschritt ② (Spektral-Arm) nur mit neuer,
   kalibrierter Artefakt-Definition — nicht mit der gebuchten 0,35-Schwelle.
5. Die D-K3-154-Metrik-Ohr-Analyse bleibt wie gebucht vom Kopf-Neutraining
   (D-K3-183) abhängig; die No-Flip-Lage ist unverändert (alle Witness-Köpfe
   Flag-AUS, keine gültigen Hör-Belege für einen Flip).

**Offene Punkte:** (a) Welche Metrik die ursprüngliche Buchung erzeugt hat,
ist nicht rekonstruierbar (kein Artefakt, kein Skript); (b) ob ein
Delta-basierter Spektral-Arm mit sauberer Kalibrierung sinnvoll ist, bleibt
eine offene Konstruktionsentscheidung; (c) das große, unkommittete
16.–18.12.-Paket im Arbeitsbaum ist weiterhin nicht committet.
