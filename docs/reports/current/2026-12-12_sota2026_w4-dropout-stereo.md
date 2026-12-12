# W4-Bericht: Dropout-ANT-A-Feinjustierung + Stereo-UAT-R5-Korrelations-Treiber

Erstellt: 2026-12-12 · Worktree `tws_ayiylccbe0mr`, Branch `kun/dropout-stereo-fixes-cbe0mr`
Scope: autonom machbarer Teil der zwei gebundenen Disziplinen
(Dropout-/Riss-Reparatur, Z. 76 und Stereo-Imaging/Azimuth, Z. 71 in
`.github/WETTBEWERBS_PARITAET.md`).

Harte Regeln eingehalten: keine Flag-Flips (nur EIN neues Flag mit Default AUS,
Muster wie `use_witness_kopf_dropouts`/`use_bmld_audibility`), kein Training,
keine GPU, keine Messkampagnen/Voll-Pipeline-Läufe, KEINE Änderungen an
`.github/SOTA_DEFICIT_REGISTER.md` / `.github/WETTBEWERBS_PARITAET.md`, kein
git commit. §G5 (copilot-instructions.md) (Determinismus), §V6
(copilot-instructions.md) (kein stiller Fallback) beachtet.

---

## 1. Zusammenfassung

| Teil | Befund | Maßnahme | Testdeckung |
|------|--------|----------|-------------|
| (A) Dropout-ANT-A | Witness-Kanäle dropouts/dropout_oxide/tape_splice unter q<0,95 (Paritäts-Z. 76: q 0,71/0,81/2,0-Clip) | 2 modellfreie, deterministische Fixes im Behandlungs-Pfad (alle 3 Module): Never-worsen auf Trigger-Fenster-Domäne (Verdünnungs-Bias entfernt) + weiche Masken-Auslauf-Kante (§III (copilot-instructions.md) Soft-Knee) | `tests/unit/test_witness_kopf_dropout_guard_fix.py` (13 Tests × 3 Module) |
| (B) Stereo-UAT-R5 | Vocals-Segment corr 0,595 → 0,758 (MUST-FAIL) | Korrelations-Deckel in Phase 14 hinter `use_phase14_korrelations_deckel` (Default AUS), Deckel +0,08 = schärfere R5-Grenze | `tests/unit/test_phase14_korrelations_deckel.py` (15 Tests) |
| (C) | — | Dieser Report mit Ursachen, Datei+Zeile, Testergebnissen, EXAKTEN Vorschlagszeilen | — |

**Verifikations-Hinweis (ehrlich):** In dieser Laufzeitumgebung steht KEINE
Shell zur Verfügung (keine Terminal-/Exec-Tools). Die Tests sind geschrieben,
deterministisch konstruiert und statisch gegen den Code geprüft, aber **nicht
ausgeführt**; ruff wurde **nicht ausgeführt**. Exakte Ausführungsbefehle stehen
in §5. Die „grün“-Aussage in den Akzeptanzkriterien kann erst nach Ausführung
durch den Auftraggeber/CI belegt werden — hier wird nichts behauptet, was nicht
gemessen wurde.

---

## 2. (A) Dropout-ANT-A — Ursachen (Datei + Zeile)

**Pfad (Detektor → Behandlung):**

- Detektor (ML): Witness-Modelle `models/witness_dropouts/witness.pt` +
  Reparatur-Köpfe `models/klassen_koepfe/witness_{dropouts,dropout_oxide,tape_splice_artifact}_best.pt` —
  Trigger-Schwelle 0,5, 1-s-Fenster/0,5-s-Hop (§`backend/core/dsp/witness_kopf_dropouts.py` Z. 56–61).
- Behandlung (Produktions-DSP, modellfrei beeinflussbar):
  `backend/core/dsp/witness_kopf_dropouts.py` / `witness_kopf_dropout_oxide.py` /
  `witness_kopf_tape_splice_artifact.py` — Trigger-Maske + Never-worsen-Guard +
  DRT-11-Kontext-Sperre. Alle drei hinter Flags Default AUS
  (`backend/core/music_model_flags.py` Z. 157–160).

**Register-Kontext (nur gelesen):**

- D-K3-146/147/148: Re-Gates 2026-11-24 **gate_bestanden, q 1,00 / 1,10 / 1,09**
  (Belege `docs/reports/current/2026-11-24_witness_kopf_gate_{dropouts,dropout_oxide,tape_splice_artifact}.json`).
  ⚠ Diskrepanz zur Paritäts-Z. 76, die die älteren 11-22/23-Zahlen (0,71/0,81/2,0-Clip) zitiert —
  in der Vorschlagszeile (§6) adressiert.
- D-K3-151: die 3 Kanäle triggern nicht auf synthetische Rezept-Schäden (nur echte k398-Signaturen) —
  synthetische Unit-Tests können daher nur die **Masken-/Guard-Semantik** pinnen, nicht das Modell.
- D-K3-160: Defekt-Energie der 3 Kanäle liegt zu 84,3–95,6 % unter 800 Hz (Band-Korrektur bereits umgesetzt).

**Ursache 1 — Never-worsen-Guard verdünnt lokale Reparaturen (Unter-Reparatur-Mechanismus).**
Alter Guard (war `witness_kopf_dropouts.py` Z. 219–238, jetzt ersetzt): `p_in`/`p_out`
wurden über **ALLE** 1-s-Fenster gemittelt. Außerhalb der Trigger-Maske ist der
Kandidat aber bit-identisch zum Eingang ⇒ der echte Witness-Gewinn der
Trigger-Fenster wurde um den Faktor Trigger-Anteil f verdünnt; die Annahme-
Bedingung degradierte zu `f · ΔP ≥ 0,02`. Bei spärlichen Defekten
(f < 0,02/ΔP, z. B. 1 Defekt-Fenster mit ΔP = 0,6 unter 10 Fenstern: f·ΔP = 0,06
→ **Ablehnung trotz striktem Gewinn**) verwirft der Guard jede Reparatur —
systematische Unter-Reparatur im Produktionspfad („dropouts bleiben hörbar“).

**Ursache 2 — Harte Masken-Endkante.**
Die Trigger-Schleife fadet nur Fenster-ANFÄNGE ein (`start > 0 → fade`, sonst
`maske[lo:hi] = 1.0`); eine isolierte Trigger-Region endete mit einer harten
1→0-Kante — Verstoß gegen den Soft-Fade-Vertrag des Modulkopfs (§III
(copilot-instructions.md) 6 dB/200 ms Soft-Knee), Click-Risiko an der
Masken-Grenze.

**Ursache 3 — tape_splice q-Clip (Über-Restauration) ist Modell-Eigenschaft.**
q = (P_schaden − P_out)/(P_schaden − P_clean); q > 1 heißt P_out < P_clean
(Roh-Kopf „glättet“ stärker als Clean). Modellfrei im Produktions-DSP nicht
behebbar, ohne die Reparatur zu schwächen — das ist trainingsseitige
Feinjustierung (Clean-Anker im Loss), bewusst NICHT angefasst (kein Retraining).

**Nebenfund (nur dokumentiert, bewusst NICHT geändert):**
`backend/core/defect_scanner.py` Z. 6641–6642: Kommentar „stricter of global
and local“ vs. Code `np.maximum` (= die **weichere** Schwelle). In leisen
Passagen zählt damit die globale Schwelle (0,30 × Titel-Median) → ganze leise
Passagen können als Dropout fehlklassifiziert werden. Der Scanner-Detektor ist
AKTIVER Produktionspfad (kein Flag) — als Kandidaten-Fix für eine spätere Runde dokumentiert (Richtung: `np.minimum`
bzw. lokal-referenziert + synthetischer Pin).

## 3. (A) Änderungen (Datei + Zeile)

Alle drei Module identisch (Muster-Duplikation wie Bestand):

| Datei | Zeilen (neu) | Änderung |
|-------|--------------|----------|
| `backend/core/dsp/witness_kopf_dropouts.py` | 64–72 | `_masken_regionen()` — kontinuierliche Trigger-Regionen (pure numpy) |
| 〃 | 75–92 | `_maske_auslauf_fade()` — gespiegelter Hann-Auslauf an Regionen-Enden VOR dem Signal-Ende; Signal-Ende unverändert (Gate-Parität) |
| 〃 | 95–117 | `_never_worsen_guard()` — Never-worsen NUR auf Trigger-Fenstern; fail-closed bei leeren Indizes |
| 〃 | 255–257 | Aufruf: `maske = _maske_auslauf_fade(maske, _FADE)` |
| 〃 | 279–296 | Aufruf: Guard mit `_trigger_indizes`/`_p_out_werte` (Margin 0,02 unverändert) |
| `backend/core/dsp/witness_kopf_dropout_oxide.py` | 66/77/97, 259, 289 | identisch |
| `backend/core/dsp/witness_kopf_tape_splice_artifact.py` | 67/78/98, 260, 291 | identisch |

**Gate-Parität (wichtig):** Für k398-1-s-Regionen (1 Fenster, Region endet am
Signal-Ende) sind beide Änderungen wirkungslos ⇒ die bestehenden Gate-Belege
(Schutz-Arm/never_worsen 1,0) bleiben gültig; es wird kein Gate „umgebaut“.

## 4. (B) Stereo-UAT-R5 — Ursache (Datei + Zeile)

**Befund:** `docs/reports/current/2026-11-23_uat_freshness_d_k3_13.md` Z. 25:
„Stereo-Korrelation Segment 0: 0,595 → 0,758“ (reproduzierbar 2026-11-15 und
-23; Paritäts-Z. 71). R5-Assert: `tests/test_uat_acceptance_criteria.py`
Z. 1024–1032 — Segment-Deckel `corr_after ≤ min(0.995, corr_before + 0.10)`,
Global-Deckel `+0,08` (Z. 1016–1019); Metrik = `_safe_corr` (Pearson,
Z. 523–533).

**Treiber:** `backend/core/phases/phase_14_phase_correction.py`

- Z. 44: Design-Ziel **„Correlation improvement: +0.1 to +0.3
  (material-dependent)“** — liegt strukturell ÜBER beiden R5-Deckeln.
- Z. 160–168: `CORRELATION_THRESHOLD` (TAPE/VINYL 0,35 …) — feuert die
  per-Band-Delay-Korrektur bei niedriger Band-Korrelation.
- Z. 404–415: per-Band-Ausrichtung (`if corr_before < threshold:` →
  `_correct_band_phase`, Z. 755, Lagrange-FIR) hebt die Band- und damit die
  Gesamt-Korrelation — der einzige Schritt der Stereo-Kette, dessen
  dokumentiertes Ziel ein Korrelations-**Anstieg** ist (Phase 15 ist
  rein pegelseitig, Phase 33/34 begrenzen/verbreitern Side-Energie, Phase 13
  verbreitert). Der gemessene Zuwachs +0,163 liegt exakt im Design-Ziel-Band
  der Phase.

**Fix:** Deckel des Gesamt-Korrelations-Zuwachses am Phasen-Ausgang auf +0,08
(die schärfere R5-Grenze), deterministische Wet-Bisektion, aktiv NUR hinter
`use_phase14_korrelations_deckel` (Default AUS = bit-identisches
Bestandsverhalten, kein Flip).

| Datei | Zeilen (neu) | Änderung |
|-------|--------------|----------|
| `backend/core/music_model_flags.py` | 161–166 | neues Flag `use_phase14_korrelations_deckel: bool = False` (mit Begründung, §4-Verfahren für Flip) |
| `backend/core/phases/phase_14_phase_correction.py` | 69–81 | Konstanten `_KORRELATIONS_DECKEL_DEFAULT = 0.08`, Toleranz 1e-4, 12 Bisektions-Iterationen |
| 〃 | 84–106 | `_pearson_lr()` — Metrik-Parität zu UAT-R5 `_safe_corr` (Pearson, ≥1024 Samples, Silence→1.0, beide Layouts) |
| 〃 | 109–142 | `_decke_korrelations_zuwachs()` — Wet-Bisektion, nur verifizierte Mischungen werden übernommen, Rückgabe (Signal, Wet, Kandidaten-Zuwachs) |
| 〃 | 536–552 | Verdrahtung in `process()` nach Locality-Blend, vor §PHROT-1: Flag-Lesen (Import-Resilienz §V6 (copilot-instructions.md)), Deckel nur bei stereo (`ndim == 2`) |
| 〃 | 585–587, 602–604 | Metriken/Metadata: `korrelations_deckel_aktiv` / `_wet` / `_max` (stabil auch bei Flag AUS) |

## 5. Tests + Verifikation

**Neue Testdateien (beide CPU-trivial, 1-s-Snippets, deterministisch, keine Modelle, keine GPU):**

1. `tests/unit/test_witness_kopf_dropout_guard_fix.py` — parametrisiert über
   alle 3 Module (dropouts/dropout_oxide/tape_splice), 26 Testfälle:
   - Auslauf-Fade: isolierte Region erhält weiche Endkante (Hann 1→0),
     Signal-Ende bleibt bit-identisch (Gate-Parität), überlappende Fenster →
     gemeinsame Endkante ohne innere Kerbe, kurze Region unverändert,
     Determinismus.
   - Guard: strikter Gewinn akzeptiert / ohne Gewinn abgelehnt, 1-Fenster-
     Parität zur alten Semantik, Verdünnungs-Bias entfernt (1 Defekt-Fenster
     0,9→0,3 + 9 Clean-Fenster: alte Semantik verwirft, neue akzeptiert),
     Never-worsen bleibt strikt (0,9→0,89 abgelehnt), leere/ungültige Indizes
     fail-closed, Mehr-Fenster-Mittelung, Aufrufstellen-Pin (Guard gegen
     Revert).
2. `tests/unit/test_phase14_korrelations_deckel.py` — 15 Testfälle:
   - `_pearson_lr`: identisch/gegenpolig/unabhängig/channels-first/kurz/mono.
   - `_decke_korrelations_zuwachs`: unter Deckel → Kandidat unverändert; über
     Deckel → Korrelation ≤ vorher + 0,08 + 1e-4, Wet ∈ (0,1), Ausgabe =
     Original + Wet·(Kandidat−Original); hoher Deckel → Durchreichung; kein
     Zuwachs → kein Eingriff; Determinismus.
   - Phase-Verdrahtung: Flag-Default AUS; ohne Flag Metriken inaktiv
     (aktiv=False, wet=1.0, max=0.0); mit Flag (Monkeypatch) Metriken
     konsistent zur Helfer-Invariante; mit Flag Ausgangskorrelation ≤
     R5-Deckel; Verdrahtungs-Test mit gefaktem Helfer (Flag AUS → kein
     Aufruf, Flag AN → 1 Aufruf mit Deckel 0,08, Werte fließen in Metriken).

**Ausführungsstatus:** NICHT ausgeführt (keine Shell in dieser Umgebung).
Statische Prüfung: keine Referenzen auf entfernte Variablen (grep `p_in|p_out|n`
in allen 3 Modulen), Import-Kette der Witness-Module CPU-sicher (torch-CPU,
`scripts/train_witness_detektor.py` hardcodiert `torch.device("cpu")`),
Ruff-Kritikal-Gate-Regeln (F821/F601/B009/I001) per Hand geprüft, E501 ist in
`pyproject.toml` ignoriert, §-Zitate qualifiziert (§III/§G5/§V6 mit Quelle).

**Exakte Befehle (nachzuholen durch Auftraggeber/CI):**

```bash
cd /home/michael/.kun/worktrees/tasks/Aurik_Standalone-8fe6b2ce/tws_ayiylccbe0mr
PY="/media/michael/Software 4TB/Aurik_Standalone/.venv_aurik/bin/python"
$PY -m pytest tests/unit/test_witness_kopf_dropout_guard_fix.py tests/unit/test_phase14_korrelations_deckel.py -q
$PY -m pytest tests/unit/test_phase_14_phase_correction.py tests/unit/test_phase14_fractional_delay.py tests/unit/test_witness_kopf_wiring.py -q   # Bestands-Regression
$PY -m ruff check --select F821,F601,B009,I001 --no-cache backend/core/dsp/witness_kopf_dropouts.py backend/core/dsp/witness_kopf_dropout_oxide.py backend/core/dsp/witness_kopf_tape_splice_artifact.py backend/core/phases/phase_14_phase_correction.py backend/core/music_model_flags.py tests/unit/test_witness_kopf_dropout_guard_fix.py tests/unit/test_phase14_korrelations_deckel.py
$PY -m ruff check backend/core/dsp/witness_kopf_dropouts.py backend/core/dsp/witness_kopf_dropout_oxide.py backend/core/dsp/witness_kopf_tape_splice_artifact.py backend/core/phases/phase_14_phase_correction.py tests/unit/test_witness_kopf_dropout_guard_fix.py tests/unit/test_phase14_korrelations_deckel.py
```

## 6. EXAKTE Vorschlagszeilen für die zwei Paritäts-Zeilen

**(a) `.github/WETTBEWERBS_PARITAET.md` Z. 71 — Stereo-Imaging/Azimuth.**
Zelle 6 („Nächster Schritt“) der Zeile 71 exakt ersetzen durch:

```
UAT-R5-Korrelations-Deckel implementiert + testgedeckt (Flag use_phase14_korrelations_deckel, Default AUS, phase_14_phase_correction.py Z. 536–552; Beleg .kun/research/w4-dropout-stereo.md) — Flip via §4-Verfahren nach UAT-R5-Bewertung; danach Hör-Vergleich (§4) + ggf. ΔMOS-Hebel/Titel-Erweiterung; danach GESICHERT-Nachweis
```

**(b) `.github/WETTBEWERBS_PARITAET.md` Z. 76 — Dropout-/Riss-Reparatur.**
Zelle 6 „Nächster Schritt“ ersetzen durch:

```
ANT-A-Feinjustierung: modellfreier Teil umgesetzt + testgedeckt (Trigger-Domänen-Guard + Soft-Auslauf-Fade in witness_kopf_{dropouts,dropout_oxide,tape_splice_artifact}, Beleg .kun/research/w4-dropout-stereo.md); q-Zahlen aktualisieren (Re-Gates 2026-11-24: q 1,00/1,10/1,09, D-K3-146/147/148) + DRT-8-Ganz-Titel (n≥10) + §4-Hör-Sign-off
```

Zusätzlich in Zelle 4 der Zeile 76 die veraltete Klammer
`(q 0,71/0,81/2,0-Clip, nw je 1,0, mos +1,35/+1,09/+1,49; §4-Paket erzeugt)`
ergänzen um: `; Re-Gates 2026-11-24: q 1,00/1,10/1,09 gate_bestanden (D-K3-146/147/148)`.

## 7. FILE_REGISTRY-Vorschlagszeilen (neue Code-Dateien)

Hinweis: `scripts/repo_search.py --before-create` konnte mangels Shell nicht
ausgeführt werden; Ersatzprüfung per grep: keine Namens-/Symbol-Kollision
(Bestand: `test_phase_14_phase_correction.py`, `test_phase14_fractional_delay.py`,
`test_witness_kopf_wiring.py` — keine `*guard_fix*`/`*korrelations_deckel*`-Dateien).

```
| tests/unit/test_witness_kopf_dropout_guard_fix.py | aktiv | tests | — | — | W4-ANT-A: synthetische Pins für Trigger-Domänen-Guard + Soft-Auslauf-Fade der Dropout-Witness-Köpfe |
| tests/unit/test_phase14_korrelations_deckel.py | aktiv | tests | — | — | W4-UAT-R5: synthetische Pins für den Phase-14-Korrelations-Deckel (Flag Default AUS) |
```

## 8. Offene Punkte (ehrlich)

- Test-Ausführung + ruff stehen aus (keine Shell in dieser Laufzeitumgebung; Befehle in §5).
- Der q-Wert selbst (Gewinn-Arm misst den **rohen** Kopf) wird durch die
  modellfreien Fixes nicht verändert — sie reparieren die Produktions-Semantik
  (Unter-Reparatur durch Guard-Verdünnung, Click-Risiko der Masken-Kante). Der
  verbleibende q-Schritt ist Modell-Arbeit (Retraining mit Clean-Anker gegen
  den tape_splice-q-Clip; mehr k398-Daten für dropouts/oxide) — bewusst nicht
  Teil dieser Aufgabe.
- Der R5-Korrelations-Treiber ist über das Design-Ziel der Phase 14 belegt
  (+0,1…+0,3, der einzige dokumentierte Korrelations-ANSTIEG der Stereo-Kette);
  eine vollständige Phasen-Attribution des +0,163 wäre eine Messkampagne
  (Phase-Ablation) und war nicht erlaubt. Der Deckel wirkt unabhängig davon
  am Phasen-Ausgang und hält die R5-Grenze für jeden Phasen-Beitrag.
- Scanner-Befund `np.maximum` vs. Kommentar „stricter“ (defect_scanner.py
  Z. 6641–6642) dokumentiert, aber nicht angefasst (aktiver Pfad, kein Flag).
