# W5 — Psychoakustik-Rest (D-K3-175 / D-K3-176): Testlücken-Schluss + Träger-/Vibrato-Kalibrierungs-Gerüst

**Datum:** 2026-12-12 · **Worktree:** `kun/psychoakustik-rest-wkhvmr` · **Modus:** rein statisch (read/grep/glob/edit/write), **keine Test-Ausführung möglich** — der Worker-Turn stellte keine Shell-/Exec-Werkzeuge bereit. Alle „grün"-Aussagen in diesem Bericht sind als **statisch verifizierte Konstruktions-Anker** gekennzeichnet; die Ausführungs-Befehle liegen in Teil 3 zur Nachziehung bereit (Haus-Muster des Vorläufer-Berichts `2026-12-12_audit_tranche2.md`).

**Harte Regeln eingehalten:** keine Flag-Flips · kein Training · keine GPU · keine Messläufe/Voll-Pipeline-Läufe (Korpus-Messung im Gerüst aktiv gesperrt, Exit 2) · keine Änderung an `.github/SOTA_DEFICIT_REGISTER.md` / `.github/WETTBEWERBS_PARITAET.md` · kein git commit · neue Code-Dateien nur nach Kollisions-Check (repo_search nicht ausführbar → Ersatz-Nachweis in Teil 4).

## Zusammenfassung

| Prüffeld | Kernbefund |
|---|---|
| **D-K3-175 Rest-Tests** | Invariante 22 (`scripts/horordnung_calibration.py:583-601`) pinnt sone 1/4/16 (rtol 0,15), acum ≈ 1,0 (±0,1), asper ≈ 1,0 (±0,15), Dauerinvarianz (2 %). Unit-Lücken: **acum-Kalibrierung** und **Schärfe-Dauerinvarianz** waren nur im Harness bzw. gar nicht gepinnt, und die Invariante selbst hatte keinen CI-Ratchet. Geschlossen: +2 Tests in `tests/unit/test_zwicker_loudness.py`, +1 neue Ratchet-Datei `tests/unit/test_horordnung_invariante_22_pin.py`. |
| **D-K3-176 Gerüst** | Neu: `scripts/traeger_vibrato_kalibrierung.py` — deterministische Synthetik-Sonden gegen die ZWEI Produktions-Zeugen (Hüllkurvenindex `forensics/medium_detector.py:1764-1771`, Tonhöhenzeuge `:1778-1782` via IF-Schätzer). Harte Kontrakte C1–C3 **nur** auf belegten Ankern (Literatur-Audit + bestehende, CI-grüne Warp-Tests), C4/C5 gemessen mit `kalibriert=false`. `--vorpruefung` nach Haus-Muster (Wohlklang-Sweep), Korpus-Messung ohne `--vorpruefung` gesperrt (Exit 2). 12 fail-closed-Vertragstests neu. |
| **Belegpflicht** | 3 neue FILE_REGISTRY-Zeilen eingebucht (Teil 4). Register-Vorschlagszeilen für D-K3-175/176 liegen in Teil 5 — **nicht selbst gebucht** (nur der Manager bucht zentral). |

---

## Teil 1 — D-K3-175: Ist-Stand, Lückenanalyse, Ergänzungen

### 1.1 Ist-Stand (Datei + Zeile)

- Register-Zeile: `.github/SOTA_DEFICIT_REGISTER.md:449` (Status `in-arbeit`; „Komponentenfehler behoben; neue Invariante 22 und Regressionstests").
- **Invariante 22** („Referenzkerne"): `scripts/horordnung_calibration.py:583-601` — misst `compute_loudness_sone` bei 40/60/80 dB SPL (soll 1/4/16 sone, `rtol=0.15`), `compute_sharpness_acum` (importiert als `iso_sharpness`) des 1-kHz-Referenztons ×0,001 (= −60 dBFS = 40 dB SPL, soll 1,0 acum ±0,1), `compute_roughness_asper` eines 70-Hz-AM-Referenzsignals (≈1,0 ±0,15) und `repeated_asper` (2× Dauer, ≤2 % Abweichung). Verdrahtet im Pre-Commit `aurik-horordnung-calibration` — läuft dort aber **nur bei backend/core-Änderungen**.
- Messkerne: `backend/core/dsp/zwicker_loudness.py:326` (`compute_sharpness_acum`, DIN 45692 über mosqito), `:339` (`compute_loudness_sone`); `backend/core/dsp/zwicker_metrics.py` (`compute_roughness_asper`).

### 1.2 Bestehende Regressionstests (bereits grün, Anker)

| Register-Aspekt | Bestehender Test |
|---|---|
| 1 kHz/40 dB SPL ≈ 1 sone, phon ≈ 40 | `tests/unit/test_zwicker_loudness.py:39` (`test_reference_1khz_40db_is_1_sone`) |
| 40/60/80 dB SPL ⇒ 1/4/16 sone (rel 0,1, enger als Harness) | `tests/unit/test_zwicker_loudness.py:60` (`test_loudness_reference_levels_and_stereo_layouts`) |
| Rauigkeit ≈ 1,0 asper + Dauerinvarianz (rel 0,02) | `tests/unit/test_psychoacoustic_frame.py` (`test_roughness_reference_and_duration_invariance`) |
| Schärfe misst das Titel-Ende, konsistent mit Gate | `tests/unit/test_psychoacoustic_frame.py` (`test_sharpness_measures_tail_and_matches_inviting_gate`), `tests/unit/test_inviting_sound_gate.py` (`test_sharpness_unabhaengig_vom_fensterstart`) |
| Kausale Zeitrekurrenz (Tail kann führende Stille nicht ändern) | `tests/unit/test_p5_time_varying_zwicker.py` (`test_nonzero_tail_cannot_change_leading_silence`) |
| DLM-Stille = 0,0 sone, 40-dB-Referenz ≈ 1,0 (Alt-API-Bug 1765 sone) | `tests/unit/test_p5_time_varying_zwicker.py` (`test_dynamic_adapter_is_calibrated_including_silence`) |

### 1.3 Offene Testlücken (Befund) und was ergänzt wurde

1. **acum-Kalibrierung war nur im Harness gepinnt** (läuft nicht bei reinen tests/-Änderungen; kein CI-Pin). → `test_sharpness_reference_1khz_40db_spl_is_1_acum` in `tests/unit/test_zwicker_loudness.py` (neu, Zeile ~179): exakter Spiegel des Invariante-22-Aufrufs (gleicher Pegel, gleiche Dauer, gleiche Toleranz ±0,1 acum). Statisch verifiziert: Aufruf identisch zum Harness-Konstrukt, das im Pre-Commit nachweislich läuft; `compute_sharpness_acum` wird von bestehenden Tests ohne Skip aufgerufen (mosqito vorhanden).
2. **Schärfe-Dauerinvarianz fehlte ganz** (Alt-API-Befund „Schärfe nur am Anfang" war nur über Fensterstart-/Gate-Tests abgedeckt, nicht über die Signaldauer des ISO-Kerns). → `test_sharpness_duration_invariance_iso_kernel` (neu, Zeile ~193): 1 s vs. 4× aneinandergereiht, rel 0,02 — dieselbe Konvention wie die bestehende Asper-Dauerinvarianz.
3. **Kein Ratchet gegen Entfernen/Aufweichen der Invariante 22** (Haus-Muster: Quelltext-Pins wie `tests/normative/test_weltklasse_kette.py`). → `tests/unit/test_horordnung_invariante_22_pin.py` (neu): pinnt alle Marker + Toleranzen (`"22) Referenzkerne (0-dBFS-Sinus=100 dB SPL)"`, `np.allclose(levels, [1.0, 4.0, 16.0], rtol=0.15)`, `abs(sharpness - 1.0) < 0.1`, `abs(asper - 1.0) < 0.15`, `abs(repeated_asper - asper) < 0.02 * asper`) und die drei Messkern-Imports; mit Selbsttest, dass der Wächter an synthetischen Verstößen auslöst. **Statisch verifiziert: alle Marker stehen wörtlich in `scripts/horordnung_calibration.py:585-601`** (per read geprüft) — der Pin-Test ist damit konstruktionssicher.

---

## Teil 2 — D-K3-176: Träger-/Vibrato-Kalibrierungs-Gerüst

### 2.1 Ist-Stand (Datei + Zeile)

- Register-Zeile: `.github/SOTA_DEFICIT_REGISTER.md:450` (Status `in-arbeit`; Blocker: „keine unabhängige Träger-/Polyphonie-/Vibrato-Kalibrierung. Historische Klassifikationsschwellen bleiben unverändert, neue Cent-Werte ausschließlich report-only.").
- Produktions-Zeugen: Hüllkurvenindex `forensics/medium_detector.py:1764-1771` (`std(diff(mittlere Hilbert-Hüllkurven 100-ms-Fenster))`, Amplituden-Proxy); Tonhöhenzeuge `:1778-1782` (konfidenzgewichteter RMS der Abweichungskurve aus `backend/core/dsp/if_wow_flutter_estimator.py:52` (`estimate_wow_flutter`)).
- Belegte Anker (nicht geändert, nur zitiert):
  - Literatur-Audit `docs/reports/spec_evidence/2026-12-12_sota_literatur_audit.md:305-310` (1-kHz-Ton, 48 kHz, 4 s, Amplitude 0,4): stationär Index **0,00000000**, 2-Hz-FM (Hub 4 Hz) **0,00025345**, 2-Hz-AM (50 %) **0,15494821**.
  - `tests/unit/test_warp_toolkit.py:17-33` (CI-grün): stationär/AM `max|dev| < 0,1` Cent und Median-Konfidenz > 0,9; 2-Hz-FM (Tiefe 0,004): corr > 0,99 und std-Verhältnis rel 0,1.
  - `tests/unit/test_forensics_medium_detector.py:33-40` (CI-grün): AM ⇒ `pitch_variation_cents_rms < 0,1`; FM ⇒ `> 4,0`.

### 2.2 Gerüst: `scripts/traeger_vibrato_kalibrierung.py` (neu, 460 Zeilen)

- **Sonden (deterministisch, kein RNG):** `sonde_stabiler_traeger` (1 kHz, 2 s), `sonde_wow_fm` (2 Hz, Tiefe 0,004 — exakt die Produktions-Testkonstruktion), `sonde_am` (2 Hz, 50 %), `sonde_polyphonie` (220+440+660, gemeinsame relative FM — Harmonischen-Konsens-Fall), `sonde_vibrato` (5,5 Hz, ±50 Cent, kumulative Phase).
- **Zwei Produktions-Zeugen:** `huellkurven_index()` und `tonhoehen_zeuge()` replizieren die Produktionsdefinitionen 1:1 (file:line im Docstring zitiert), keine Eigenmetrik.
- **Harte Kontrakte C1–C3** (fail-closed, Exit 1 bei Verletzung), nur auf den belegten Ankern mit Sicherheitsabstand:
  - C1 stabiler Träger: Index < 1e-4 (Anker 0,0) UND max|dev| < 0,1 Cent UND Konfidenz > 0,9.
  - C2 Wow-FM: corr > 0,99, std-Verhältnis rel 0,1 (Test-Anker) UND Index < 1e-3 (FM-Blindheit; Anker 2,5e-4).
  - C3 AM-Rejektion: Index > 0,05 (Anker 0,155) UND max|dev| < 0,1 Cent — **Unabhängigkeits-Nachweis der beiden Zeugen** (Hüllkurve misst AM, Pitch weist AM zurück).
- **C4/C5 „vorbereitet":** Polyphonie- und Vibrato-Sonde werden gemessen (rms, corr zu Wahrheit, Index), strukturell fail-closed (leere/nichtendliche Messkurve = Verletzung), aber mit `"status": "vorbereitet"`, `"kalibriert": false` — Annahme-Schwellen liefert erst die Kampagne. **Nichts erfunden.**
- **Report-only:** jede Sonde trägt `"report_only": true`; Top-Level `klassifikationsschwellen_unveraendert: true`; das Skript enthält **keine** Klassifikationslogik (Quelltext-Pin im Test). JSON-Beleg `aurik.traeger_vibrato_kalibrierung/1`, Default `docs/reports/current/<datum>_traeger_vibrato_kalibrierung.json`.
- **`--vorpruefung`** (Haus-Muster `scripts/wohlklang_ordnungs_sweep.py:165,229-232`): prüft einen Korpus (48-kHz-WAV, 1–2 Kanäle, ≥ 1 s, SHA-256) **ohne jede Messung**; Ausgabe `TRAEGER_PREFLIGHT: … keine Messung ausgeführt`; ungültige Eingaben ⇒ Exit 1.
- **Messsperre:** `--korpus` ohne `--vorpruefung` ⇒ `MESSSPERRE` + Exit 2 — lange Messläufe sind der Kampagne vorbehalten und vom Gerüst ausdrücklich verboten. §G5 (copilot-instructions.md) (kein `time.time()`, kein RNG in Entscheidungslogik), §V6 (fail-closed-Fehlerpfade mit Meldung), CPU-only, kein Training.

### 2.3 Fail-closed-Tests: `tests/unit/test_traeger_vibrato_kalibrierung.py` (neu, 12 Tests)

Sonden-Determinismus/Skalierung · C1–C3 erfüllt auf Ankern · Zeugen-Unabhängigkeit (AM↔Hüllkurve, FM↔Pitch) · **Verletzungs-Beweis** (stationäres Signal in den FM-Kontrakt ⇒ `verletzt`, per monkeypatch) · C4/C5 `kalibriert=false` · Report-Schema + Exit 0 (tmp_path) · Vorprüfung akzeptiert gültigen Korpus / weist leer·kein-WAV·44,1 kHz·<1 s ab · `--vorpruefung` ohne Korpus ⇒ Exit 1 · Korpus ohne Vorprüfung ⇒ Exit 2 · Quelltext-Pin gegen Klassifikationslogik. Laufzeit: nur kurze Synthetik-Sonden (~10 `estimate_wow_flutter`-Aufrufe à 2–3 s), vergleichbar `test_warp_toolkit.py`.

---

## Teil 3 — Testergebnisse & Verifikation

**Ehrlicher Status: keine Laufzeit-Ausführung in diesem Turn möglich** (kein Shell-/Exec-Werkzeug verfügbar; `user_input`/Schedule-Werkzeuge ebenfalls nicht nutzbar). Es wird **kein** Testergebnis behauptet, das nicht gemessen wurde.

Durchgeführt: statische Verifikation —

- Invariante-22-Marker wörtlich in `scripts/horordnung_calibration.py:583-601` geprüft (Ratchet-Test konstruktionssicher).
- Alle Kontrakt-Toleranzen des Gerüsts auf belegte Anker (Audit-Zahlen + bestehende, CI-grüne Test-Asserts) zurückgeführt; jede Sonden-Konstruktion ist wörtlich die Produktions-Testkonstruktion.
- Importpfade/Signaturen geprüft: `estimate_wow_flutter(audio, sr, f0_hz=…) → (dev, times, conf)`, `scripts.*`-Importmuster wie in ~80 bestehenden Testdateien, `compute_sharpness_acum` in `zwicker_loudness.py:326`.
- Kollisions-Check für neue Namen repo-weit per grep (0 Treffer) — Ersatz für `scripts/repo_search.py --before-create` (nicht ausführbar, siehe Teil 4).

**Nachzuziehen im Haupt-Checkout (Manager):**

```bash
cd /home/michael/.kun/worktrees/tasks/Aurik_Standalone-8fe6b2ce/tws_mxg6jbwkhvmr
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -m pytest \
  tests/unit/test_zwicker_loudness.py \
  tests/unit/test_horordnung_invariante_22_pin.py \
  tests/unit/test_traeger_vibrato_kalibrierung.py -q
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -m ruff check \
  scripts/traeger_vibrato_kalibrierung.py \
  tests/unit/test_traeger_vibrato_kalibrierung.py \
  tests/unit/test_horordnung_invariante_22_pin.py tests/unit/test_zwicker_loudness.py
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -B \
  scripts/traeger_vibrato_kalibrierung.py --ausgang /tmp/w5_tvk.json
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -B \
  scripts/traeger_vibrato_kalibrierung.py --vorpruefung --korpus <48k-wav-ordner>
```

Erwartung (statisch begründet, **nicht gemessen**): 2+2+12 Tests grün; ruff clean (Zeilenlänge ≤ 120, Importe sortiert, keine kritischen Regeln verletzt — per Konstruktion geprüft); Skript Exit 0 mit „alle harten Kontrakte erfüllt".

---

## Teil 4 — FILE_REGISTRY-Zeilen (bereits eingebucht in `.github/FILE_REGISTRY.md`)

```markdown
| scripts/traeger_vibrato_kalibrierung.py | ACTIVE | scripts | ja | — | D-K3-176 (2026-12-12): Unabhängiges Träger-/Vibrato-Kalibrierungs-Gerüst — deterministische Synthetik-Sonden (stabil/FM/AM/Polyphonie/Vibrato) gegen die ZWEI Produktions-Zeugen (Hüllkurvenindex forensics/medium_detector.py:1764-1771, Tonhöhenzeuge :1778-1782 via if_wow_flutter_estimator); harte Kontrakte C1–C3 nur auf belegten Ankern (Literatur-Audit 2026-12-12 + Warp-Tests), C4/C5 vorbereitet (kalibriert=false); alle Cent-Werte report-only, keine Klassifikationsschwellen; --vorpruefung nach Haus-Muster (48-kHz-WAV/SHA-256, keine Messung), Korpus-Messung gesperrt (Exit 2); §G5 (copilot-instructions.md), CPU-only, kein Training |
| tests/unit/test_traeger_vibrato_kalibrierung.py | ACTIVE | tests/unit | ja | — | D-K3-176-Vertragstests (2026-12-12, modellfrei, 12): Sonden-Determinismus, harte Kontrakte C1–C3 auf Produktions-Ankern, Zeugen-Unabhängigkeit (AM↔Hüllkurve, FM↔Pitch), Fail-closed bei Verletzung, C4/C5 kalibriert=false, Report-Schema + Exit 0, Vorprüfung akzeptiert/weist ab, Messsperre Exit 2, Quelltext-Pin gegen Klassifikationslogik |
| tests/unit/test_horordnung_invariante_22_pin.py | ACTIVE | tests/unit | ja | — | D-K3-175 (2026-12-12): Quelltext-Ratchet der Kalibrierungs-Invariante 22 (scripts/horordnung_calibration.py) — Referenzkerne sone 1/4/16 (rtol 0,15), acum ≈ 1,0 (±0,1), asper ≈ 1,0 (±0,15), Dauerinvarianz 2 %, Messkern-Imports; mit Selbsttest, dass der Wächter an synthetischen Verstößen auslöst |
```

Hinweis Write-Gate: `scripts/repo_search.py --before-create` war mangels Shell nicht ausführbar; Ersatz-Nachweis = repo-weiter grep auf `traeger_vibrato|traeger_kalibrierung|horordnung_invariante` (0 Treffer) + kein Namens-/Symbol-Konflikt in der Registry. `tests/unit/*.py` unterliegen dem Write-Gate nicht (`CODE_SCOPE_RE` in `scripts/file_registry_check.py:33`), sind der Haus-Konvention folgend trotzdem registriert.

---

## Teil 5 — EXAKTE Vorschlagszeilen für das SOTA-Defizit-Register (Manager bucht zentral; hier NICHT selbst geändert)

### 5.1 D-K3-175 (ersetzt `.github/SOTA_DEFICIT_REGISTER.md:449`)

```markdown
| D-K3-175 | Widersprüchliche psychoakustische Einheiten und Zeitmodelle: Dauerabhängigkeit der Rauigkeit, Schärfe nur am Anfang, 1-kHz-/40-dB-Ton 4,13 statt etwa 1 sone in der Alt-API; DLM-Stille 1765 sone. | K3 | musik | Gemeinsame Messkerne in `backend/core/dsp/zwicker_loudness.py` und `backend/core/dsp/zwicker_metrics.py`: ISO-/DIN-Basis, Daniel-Weber-Referenzparität, kausale Zeitrekurrenz und fail-closed Einladungs-Messstatus implementiert. Rest-Lücken der Invariante 22 geschlossen (2026-12-12): DIN-45692-Schärfe-Kalibrierung 1 kHz/40 dB SPL ≈ 1,0 acum (±0,1) als Unit-Test, Schärfe-Dauerinvarianz des ISO-Kerns (rel 0,02) und Quelltext-Ratchet der Invariante 22 (Marker + Toleranzen, mit Selbsttest). | in-arbeit | Komponentenfehler behoben; Invariante 22 vollständig regressionsgepinnt (Unit-Ebene + Ratchet). Kein Beleg für vollständige Normzertifizierung, Gesamtketten-Never-worsen oder neue Panelkalibrierung. Binaurale Lautheit, LTL und dimensionslose Komfort-/Tonalitäts-Proxys bleiben gesondert zu qualifizieren; keine ECMA-418-2:2025-Behauptung. | `tests/unit/test_p5_time_varying_zwicker.py`, `tests/unit/test_psychoacoustic_frame.py`, `tests/unit/test_inviting_sound_gate.py`, `tests/unit/test_zwicker_loudness.py`, `tests/unit/test_horordnung_invariante_22_pin.py`, `docs/reports/spec_evidence/2026-12-12_sota_literatur_audit.md` |
```

### 5.2 D-K3-176 (ersetzt `.github/SOTA_DEFICIT_REGISTER.md:450`)

```markdown
| D-K3-176 | Träger-Hüllkurvenindex ist kein Wow-/Flutter-Maß; der IF-Kandidat hatte falschen Phasenvorschub, ungenutzte F0 und falsche Warp-Richtung. | K3 | musik | `backend/core/dsp/if_wow_flutter_estimator.py`: IF-/Sinc-Kern korrigiert, AM/FM-/Layout-/Null-Warp-Tests; separater Tonhöhenzeuge in `forensics/medium_detector.py`. Kalibrierungs-Gerüst `scripts/traeger_vibrato_kalibrierung.py` (2026-12-12): deterministische Synthetik-Sonden gegen beide Produktions-Zeugen; harte Kontrakte C1–C3 auf belegten Ankern (Literatur-Audit + Warp-Tests), C4 (Polyphonie)/C5 (Vibrato) gemessen und als „vorbereitet“ (kalibriert=false) ausgewiesen; `--vorpruefung` nach Haus-Muster, Korpus-Messung gesperrt. | in-arbeit | Technische Kernfehler behoben; unabhängige Träger-/Vibrato-Kalibrierung als Gerüst vorhanden (Synthetik-Sonden + fail-closed-Kontrakte + Vorprüfung). Die eigentliche Kalibrierungskampagne (Real-Korpus, Annahme-Schwellen für Polyphonie/Vibrato) steht aus. Historische Klassifikationsschwellen bleiben unverändert, neue Cent-Werte ausschließlich report-only. | `tests/unit/test_warp_toolkit.py`, `tests/unit/test_forensics_medium_detector.py`, `tests/unit/test_traeger_vibrato_kalibrierung.py`, `scripts/traeger_vibrato_kalibrierung.py`, `.github/specs/05_material_system.md` |
```

---

## Geänderte/neue Dateien

| Datei | Art |
|---|---|
| `tests/unit/test_zwicker_loudness.py` | geändert (+2 Regressionstests, Docstring) |
| `tests/unit/test_horordnung_invariante_22_pin.py` | neu (Ratchet + Selbsttest) |
| `scripts/traeger_vibrato_kalibrierung.py` | neu (Gerüst, ~460 Zeilen) |
| `tests/unit/test_traeger_vibrato_kalibrierung.py` | neu (12 fail-closed-Tests) |
| `.github/FILE_REGISTRY.md` | geändert (+3 Zeilen) |
| `.kun/research/w5-psychoakustik-rest.md` | neu (dieser Bericht) |

Nicht angefasst: `.github/SOTA_DEFICIT_REGISTER.md`, `.github/WETTBEWERBS_PARITAET.md`, alle Produktions-/Backend-Module, Flags/Schwellwerte.
