# D-K3-187-Forensik — Hypothesen-Katalog + Repro-Plan — 2026-12-20

**Gegenstand:** Volltitel-Sweep Titel 1 („Elke Best - Mein Ticket ist immer
offen" (1976), Rezept vinyl): `voll_rollback=true` („§2.44/§2.49 Final-Ausgabe-
Audio-Gate … Rollback auf sicheren finalen Exportpuffer").
**Methode:** statische Code-Forensik (CPU, parallel zum laufenden Sweep);
Repro-Skript liegt unter `temp_repro/dk3187_repro.py` (gitignored).

## Rekonstruierte Kausalkette (Code + Log)

1. `backend/core/unified_restorer_v3.py` ≈ Z. 23145 ff.: Der §2.44-Rollback setzt
   `_final_safe_target = analysis_audio` (der Eingabe) — die „sichere
   Exportpuffer"-Semantik ist die Never-worsen-Durchreichung.
2. Auslöser davor: `_hpi_result.passed = False` — Log:
   `HPI(Restoration)=0.7599 passed=False ref=degraded_input (mert=0.984
   timbral=0.974[in=0.998 ref=0.961] …)`. **Die degradierte Eingabe wird
   perzeptiv BESSER bewertet als die Restauration** (Input-Timbral 0,998 —
   nahezu perfekt).
3. `§P0-1 Final-Ausgabe af=0.000 vs Pipeline-Baseline 0,997` ist das
   dokumentierte **D-K3-66-Messartefakt** (Carrier-Checkpoint-Referenz misst
   erfolgreiche Restaurierungs-Deltas strukturell als Artefakt): der
   eingebaute False-Positive-Schutz klempt af auf 0,847 (0,997 − 0,15) —
   Code funktioniert wie gebaut (Z. 23056 ff.).
4. Vorausgegangen: §CALIB af_veto 8× (rs=64 depth=2 mat=shellac, veto 0,589 <
   Basis 0,65) — die Phasen-Ausgaben wurden wiederholt verworfen; Predictive
   Guard übersprang phase_19/23/29; **DeepFilterNet Quality-Guard:
   „Degradation → Rollback. RMS=0.0 dB Crest=0.044"** (`plugins/
   apollo_phase0_integration.py` ≈ Z. 460 ff.) — die DFN-Ausgabe war
   form-los (Crest 0,044 ≈ konstantes Signal).

## Hypothesen

- **H1 (primär) — Rezept/Korpus:** Die Vinyl-Schädigung auf diesem Titel ist
  perzeptiv so mild, dass der Input die Pipeline schlägt (Never-worsen macht
  das Richtige — Durchreichung). Prüfung: Schaden vs. Clean objektiv
  (af/HPI/defektlast/musik_mos) — ist der Schaden überhaupt hörbar/reparierbar?
- **H2 (sekundär) — DFN-Form-Garbage auf Shellac/Vinyl:** DFN liefert bei
  diesem Material Crest 0,044 (Garbage) — der Form-Guard rollt korrekt zurück,
  aber die Stufe verliert damit jede Wirkung auf diesem Material.
  Prüfung: DFN-Stufe isoliert auf 60-s-Ausschnitt (CPU) → Ausgabe-Crest.
- **H3 (Messartefakt, kein Bug):** af=0.000 → Clamp auf 0,847 ist das
  D-K3-66-Muster; wirkt wie gebaut.
- **H4 (Gate-Semantik):** Der Sweep zählt jede Safe-Durchreichung als
  `voll_rollback` — die Gate-Anforderung „jeder Korpus-Titel wird verbessert"
  kollidiert mit dem Never-worsen-Boden, wenn ein Korpus-Titel perzeptiv
  nicht reparierbar ist. Lösungsoptionen (NACH H1-Prüfung): (a) Rezept-Tiefe
  des Titels erhöhen, sodass der Schaden hörbar/reparierbar ist (Korpus-Bau);
  (b) Sweep-/Gate-Semantik für dokumentierte Safe-Passthroughs präzisieren
  (normative Änderung — nur mit Maintainer-Freigabe, keine Schwellen-Lockerung).

## Repro-Plan (`temp_repro/dk3187_repro.py`)

1. **Teil 1 (CPU, jetzt):** Vinyl-Datei (`~/Musik/sweep_korpus_2026/…(vinyl).wav`)
   vs. Clean-Original laden; af/HPI/defektlast/musik_mos beidseitig → H1.
2. **Teil 2 (CPU, jetzt):** 60-s-Ausschnitt durch die DFN-Stufe (ONNX-CPU) →
   Crest/rms_delta/SpecVar → H2.
3. **Teil 3 (GPU, nach SWEEP_ENDE):** 90-s-Ausschnitt durch den vollen
   Produktionspfad mit Stadien-Tracing; identifiziert die letzte wirkende
   Stufe vor dem Rollback und bestätigt H1/H2 am lebenden Pfad.

## Entscheidungslogik

- H1 bestätigt + Schaden objektiv mild → Korpus-Fix (Rezept-Tiefe) und/oder
  Gate-Semantik-Entscheidung durch den Maintainer; KEIN Pipeline-Fix nötig.
- H2 bestätigt → DFN-Wrapper-Fix für Shellac/Vinyl (Form-Guard-Erweiterung
  nach D-K3-45-Muster, mit Gegenprobe).
- Beides bestätigt → beides fixen, dann Resweep (Resume-Semantik).
