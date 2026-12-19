# Spektral-Arm im Gesundheits-Gate — kalibrierte Neu-Definition (D-K3-113 Folge-Schritt ②) — 2026-12-19

**Maschinenlesbar:** `docs/reports/current/2026-12-19_spektral_arm_kalibrierung.json`
**Code:** `scripts/pruefe_stimuli_gesundheit.py` (Schema `aurik.stimuli_gesundheit/3`),
fail-closed-Verdrahtung `scripts/hoersitzung.py` (`_pruefe_paar`), Tests
`tests/unit/test_pruefe_stimuli_gesundheit.py`.

## 1. Warum die gebuchte 0,35-Schwelle unbrauchbar war

Die Register-Buchung D-K3-113 (14/126, Ton-Dominanz 0,357–0,496 vs. 0,050–0,187)
war nicht reproduzierbar (Beleg `2026-12-19_witness_tonal_dominanz_befund.md`):
Ton-Dominanz ≥ 0,35 gilt für **108/114 Reparatur- UND 107/114 Bestand-Hälften**
— Musik ist tonal. Ein Arm mit dieser Schwelle hätte nahezu jede Witness-
Hörsitzung fail-closed blockiert. Die Folge-Aufgabe lautete daher: kalibrierte
Neu-Definition oder Entfall.

## 2. Die kalibrierte Definition

Artefakt = **stationärer Schmalband-Ton im Reparatur-Delta (Kandidat − Bestand,
gleiche Song-Offsets), der im Bestand kein Gegenstück hat.** Je Fenster
(Hann 4096, Hop 1024, Energie-Spektrum, Mono-Mix, Band 30 Hz–8 kHz):

| Kriterium | Grenze | Bedeutung |
|---|---|---|
| `f_anteil` | ≥ 0,8 | Anteil der Fenster, deren lautester Band-Bin im Modus-Bin (±2) liegt (Stationarität) |
| `s_med` | ≥ 0,25 | Median der Modus-Bin-Energieanteile im Delta (Schmalband-Dominanz) |
| `bestand_anteil` | ≤ 0,10 | Bestand-Anteil am selben Bin — darüber = vorhandener Ton, dessen **Entfernung** legitim ist (Hum-Fall) |

Alle drei Kriterien gleichzeitig ⇒ Artefakt. Fail-closed nur für `witness_*`-
Blöcke (D-K3-180-Muster: `stimuli_gueltig: false`, Exit 3); alle anderen
Blöcke report-only. DC-/Drift-Bins sind ausgeschlossen (DC-Bin-Falle der
Ton-Dominanz-Messung).

## 3. Kalibrierung (Zahlen, maschinell)

| Fall | Ergebnis | Messwerte |
|---|---|---|
| **114 historische Paare** (sitzung_witness_heil, b50c8cd3280c) | **0 Flags** | s_med max 0,239 (< 0,25), f_anteil max 0,818 |
| Injizierter Buzz 180 Hz, −32 dBFS | **Flag** | f_anteil 1,0 · s_med 0,563 · bestand_anteil 0,019 |
| Injizierter Buzz 180 Hz, −40 dBFS | **Flag** | identisch (Delta = reiner Ton, pegelunabhängig) |
| Hum-**Entfernung** 50 Hz, −26 dBFS (legitime Reparatur) | **kein Flag** | bestand_anteil 0,152 > 0,10 unterdrückt |
| Durchreichung Kandidat = Bestand (Guard-Verwerfung) | **kein Flag** | kein Fenster messbar |

Die schmalbandigen Musik-Töne der Sitzung (107,7/183/215,3 Hz mit Flachheit
≤ 0,01) liegen **beidseitig** und erzeugen im Delta entweder keinen Befund
(Durchreichung) oder zu geringe Dominanz — sie flaggen nicht.

**Ehrliche Grenze:** Ein entferntes Bestand-Gegenstück unterhalb von
`bestand_anteil` 0,10 (z. B. sehr leiser Hum ≈ −40 dBFS) würde als Artefakt
gewertet. In generierten Witness-Paaren tritt das praktisch nicht auf (der
Erzeuger rendert nur, wo der Detektor getriggert hat — der Defekt ist dort
prominent); der Arm bleibt bewusst fail-closed zugunsten der Hör-Instanz
und der Befund ist je Versuch im JSON reportiert.

## 4. Verifikation

- **Unit-Tests:** `tests/unit/test_pruefe_stimuli_gesundheit.py` + `test_hoersitzung.py` **91/91 grün**
  (5 neue Arm-Tests: Buzz-Erkennung −32/−40 dBFS, gesundes Musikpaar, Hum-Entfernung,
  Durchreichung, Sitzungs-Fail-closed nur für witness_*).
- **Integration:** `pruefe_stimuli_gesundheit.py --sitzung …/sitzung_witness_heil` → **0 Schmalband-Flags**
  (Exit 3 weiterhin nur durch die 4 bekannten Alt-Pegel-Löcher des Session-Cache vom 16.12.).
- Schema-Bump `/2 → /3` (additiv; Verbraucher-Tests angepasst).

## 5. Folgen

- D-K3-113 Folge-Schritt ② ist mit dieser kalibrierten Definition **umgesetzt**;
  Folge-Schritt ① (Kopf-/Splice-Lokalisierung eines Tonal-Artefakts) bleibt
  entfallen (kein messbares Ziel, Messung 2026-12-19).
- Künftige Witness-Hörsitzungen lehnen Paare mit stationärem, bestand-fremdem
  Schmalband-Ton automatisch ab (`stimuli_gueltig: false`) — die Lücke aus
  dem „Rechteck"-Hörbefund ist geschlossen, ohne gesunde Sitzungen zu blockieren.
- Kein Flag-Flip, keine Schwellen-Änderung bestehender Arme (Rechteck/Dauer-Clip/
  Pegel-Loch unverändert); kein klangwirksamer Eingriff in den Produktionspfad.
