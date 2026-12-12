# W6 — BMLD erreicht den Produktions-Defekt-Audibility-Gate (D-K3-179)

Worktree-Branch: `kun/bmld-gate-integration-c5nud4` · Stand 2026-12-12 · Arbeitssprache Deutsch.

Grundlage: Tiefeninventur `docs/reports/current/2026-12-12_tiefeninventur_gesamt.md`
(Commit 53ac32e0 = D-K3-179), Register-Zeile D-K3-179 (`.github/SOTA_DEFICIT_REGISTER.md`,
NUR gelesen — nicht geändert), BMLD-Verdrahtung aus Commit 3b31ae02 (D-K3-177).

---

## 1. Ursachenanalyse (Datei + Zeile)

### 1.1 Wo das MPEG-1-Modell rechnet (`backend/core/dsp/audibility_gate.py`)

Der Produktions-Defekt-Audibility-Gate entscheidet über
`defect_audibility_from_signal` (aufgerufen aus `defect_audibility_gate.canonical_audibility_verdicts`):

| Schritt | Datei + Zeile | Formel/Skala |
|---|---|---|
| Masker = Kontext um den Defekt (Defektstelle genullt) | `audibility_gate.py:179–180` (`before[d0-w0:d1-w0] = 0.0`) | Zeitbereich, mono |
| Maskierungsschwelle aus dem ISO-11172-3-Bark-Modell | `audibility_gate.py:207,212` (`compute_masking_threshold_db`; `threshold_db = np.max(np.percentile(thr[:, band_idx], 75, axis=0))`) | **relative Energie-dB** (kein dB SPL, deshalb KEIN Pegel-JND-Floor — dokumentiert `audibility_gate.py:213–214`) |
| Defekt-Delta: 512-Punkt-Hann, zentriert auf die Defektregion, Bark-Band-Energie | `audibility_gate.py:237` (`delta_db = 10·log10(max(e_d) + 1e-12)`) | gleiche relative Energie-dB-Domäne |
| Verdikt | `audibility_gate.py:238` (`audible = delta_db > threshold_db`) | mono, **ohne binauralen Term** |

Der Zwicker-Pfad (`_defect_audibility_zwicker`, `audibility_gate.py:328–377`) misst in
dB SPL und addiert als EINZIGEN Schwellen-Term den Pegel-JND-Floor
(`audibility_gate.py:355–356`, `_threshold_with_jnd_floor`) — ebenfalls ohne binauralen Term.

### 1.2 Wo die BMLD-Schätzung rechnet (Durlach 1963 EC, NπS0 ≈ 15 dB)

`backend/core/dsp/interaural_cues.py`:

- `interaural_cues.py:393` — `_EC_INTERNAL_NOISE = 0.063` (normierte interne Rauschvarianz des EC-Modells).
- `interaural_cues.py:396–412` — `bmld_release_db(masker_corr, target_corr)`:
  `SNR_sum = (1+ρ_t)/(1+ρ_m+σ²)`, `SNR_diff = (1−ρ_t)/(1−ρ_m+σ²)`, `best = max(sum, diff, 1.0)`,
  `release = 10·log10(best)` ⇒ N0S0 = 0 dB, NuS0 ≈ 2,7 dB, NπS0 ≈ 15 dB;
  Freisetzung **≥ 0** (kann die Schwelle nur SENKEN, nie anheben).

### 1.3 Warum BMLD das Gate nicht erreicht (drei Kausal-Ketten)

1. **Funktional — das Gate hat keinen binauralen Term.** Der einzige BMLD-Einbauort ist
   `audibility_targets.residual_audibility` (POST-Reparatur-Zielabnahme, D-K3-177):
   `audibility_targets.py:195–215` (`if stereo_pair is not None: …`,
   `binaural_release_db = min(_BINAURAL_RELEASE_MAX_DB, bmld_release_db(…))` Cap 6 dB
   `audibility_targets.py:54`, `threshold_db_eff = threshold_db + temporal_boost_db + binaural_boost_db`).
   Dieser Pfad erreicht nur die Declick-Zielabnahme
   (`repair_objective_met(use_bmld=…)` ← `declick_core._log_repair_objective:326–328`).
   `defect_audibility_from_signal` (das PRE-Reparatur-/Produktions-Verdikt, `audibility_gate.py:152`) hatte bislang
   weder einen `stereo_pair`-Parameter noch einen Freisetzungs-Term.
2. **Strukturell — die Produktions-Instanz kollabiert Stereo vor dem Aufruf.**
   `defect_audibility_gate.canonical_audibility_verdicts` (Stand VOR diesem Diff):
   `mono = a.mean(axis=0/1)` (jetzt `defect_audibility_gate.py:344/348`) und
   `sig = SanitizedSignal(mono)` + `defect_audibility_from_signal(…)` (jetzt
   `defect_audibility_gate.py:369/376–378`). Damit ist die interaurale Konfiguration
   (Lowband-Korrelation 250 Hz–1 kHz) VOR der Messung vernichtet; genau hier speist der
   Produktionsbericht `defect_residual_audibility` (unified_restorer_v3.py →
   evaluate_full_song_audibility → evaluate_defect_audibility) ein.
3. **Skalen — Freisetzung ist ein Schwellen-Term, kein Delta-Term.** Die EC-Freisetzung
   (dB) ist ein multiplikativer binauraler SNR-Vorteil: korrekt wäre
   `threshold_eff = threshold_db − release_db` in der jeweiligen dB-Domäne des Modells
   (analog `audibility_targets.py:215`). Ein solcher Term fehlte im Gate vollständig.

Konsequenz (ehrlich): das Produktions-Gate unterschätzt die Hörbarkeit von Restdefekten
in Stereo-Signalen, sobald sich die interaurale Konfiguration von Maskierer und Ziel
unterscheidet (NπS0: bis 15 dB, breitbandig konservativ auf 6 dB gedeckelt).

---

## 2. Implementierter Diff (Integration HINTER `use_bmld_audibility`, Default AUS)

Geändert (kein Commit):

| Datei | Änderung |
|---|---|
| `backend/core/dsp/audibility_gate.py` | `SanitizedSignal` optionaler Slot `stereo` (channels-first 2×N, fail-closed verworfen bei unbrauchbarer Form; `arr` bleibt bit-identisch die bisherige Ravel-Kollabierung). `defect_audibility(…, use_bmld=False)` reicht bei Stereo-Eingang das Paar mit. `defect_audibility_from_signal(…, use_bmld=False)`. Neue Helfer `_binaural_release` (Zeile 247; EC über Lowband-Korrelationen, Argument-Reihenfolge wie D-K3-177, Cap aus `audibility_targets._BINAURAL_RELEASE_MAX_DB`) und `_apply_bmld_verdict` (Zeile 269; `threshold_bmld = threshold_db − release_db`, `audible = mono OR audible_bmld`, fail-closed 0 dB, Zusatz-Schlüssel nur bei Flag AN). Zwicker- und MPEG-1-Pfad führen den Merge identisch aus. |
| `backend/core/defect_audibility_gate.py` | `canonical_audibility_verdicts(…, *, use_bmld: bool \| None = None)`: `None` ⇒ liest `music_model_flags.use_bmld_audibility` (Import-Fehler ⇒ AUS, §V6 (copilot-instructions.md)); bei AN wird das channels-first-Paar (beide Layouts normalisiert) an `SanitizedSignal(mono, stereo=…)` und `use_bmld=…` an die Gate-Instanz gereicht (Zeilen 320–328, 337–352, 369–378). Flag AUS ⇒ exakt der bisherige Mono-Pfad. |
| `backend/core/music_model_flags.py` | Kommentar der Flag-Zeile um die D-K3-179-Verdrahtung ergänzt (kein Wert geändert — **kein Flag-Flip**, Default bleibt `False`). |
| `tests/normative/test_audibility_gate_bmld.py` | NEU — Fail-closed-Norm-Suite (s. §3). |
| `.github/FILE_REGISTRY.md` | Neue Zeile für die Testdatei; Zeilen `audibility_gate.py` und `defect_audibility_gate.py` um die D-K3-179-Erweiterung ergänzt (Wortlaut s. §5). |

Konservative Regel (Aufgaben-Vorgabe): **der lautere/audiblere Befund gewinnt** —
`audible = audible_mono OR audible_binaural`. Da die Freisetzung ≥ 0 dB ist, wird ein
Defekt durch BMLD nie unhörbarer, nur hörbarer; die OR-Formulierung ist explizit
implementiert und getestet (nicht implizit über den Schwellenvergleich).

Klangwirksamkeit — ehrliche Einordnung (§3 der Aufgabe): Der Gate-Verdikt-Wechsel
(masked → audible) ist KLANGWIRKSAM (er steuert Status, Nachbehandlungs-Queue und
Degradation). Deshalb gilt wie bei D-K3-177:
**Aktivierung NUR nach Neu-Sweep (10.15.0) + System-Abnahme (Tier 1, §G15 (copilot-instructions.md));
kein Flag-Flip.** Bis dahin bleibt der Default AUS ⇒ bit-identisch zum Ist-Verhalten.

---

## 3. Fail-closed-Tests (synthetisch, model-frei)

Datei: `tests/normative/test_audibility_gate_bmld.py` — 12 Tests.
Feed: diotischer 2-kHz-Masker + antiphasischer 500-Hz-Anteil (Lowband-Korrelation des
Kontexts ≈ −1 = Nπ), diotischer Ton-Burst-Defekt (Ziel-Korrelation ≈ +1 = S0);
Kalibrierung des Defekt-Pegels gegen die gemessene MPEG-1-Schwelle (Delta = Schwelle − 3 dB).

| Test | Beweist |
|---|---|
| `test_default_use_bmld_off_bit_identical_core` | Default == `use_bmld=False` == explizit geravelter Mono-Eingang (Verdikt-Gleichheit, 4-Schlüssel-Form) |
| `test_from_signal_off_bit_identical_with_stereo_attached` | Angehängtes Stereo-Paar ohne Flag ändert nichts |
| `test_bmld_npis0_cap_6db_flips_verdict` | **BMLD-Formel vs. MPEG-1-Kurve:** NπS0 ⇒ Freisetzung 6 dB (Cap), Schwelle sinkt um 6 dB, mono maskierter Defekt wird binaural hörbar; Kontext-Korrelation < −0,9 (Defektstelle im Masker genullt), Ziel > 0,9; Determinismus |
| `test_bmld_n0s0_no_release` | Diotisch+diotisch ⇒ 0 dB ⇒ Verdikt identisch zum Mono-Bein |
| `test_bmld_fail_closed_mono_and_invalid_pairs` | Mono-Eingang, 3-Kanal-Paar, fehlendes Paar ⇒ 0 dB ⇒ Mono-Verdikt |
| `test_bmld_measurement_error_fail_closed` | Messfehler im BMLD-Bein ⇒ 0 dB, Verdikt = Mono-Bein (§V6 (copilot-instructions.md)) |
| `test_oder_regel_lauterer_befund_gewinnt` | Mono hörbar ⇒ hörbar (nie unhörbarer); beide unhörbar ⇒ unhörbar |
| `test_bmld_zwicker_path_merges` | Zwicker-Pfad (ISO 532-1) führt den Merge aus; ohne Flag bit-identisch |
| `test_bmld_empty_defect_skippable` | Leere Defektregion: Bestandsverhalten unverändert |
| `test_canonical_gate_off_bit_identical` | Kanonische Verdikte: Mono- und Stereo-Eingang mit Flag AUS identisch |
| `test_canonical_gate_bmld_on_reaches_production` | **Produktions-Nachweis:** `evaluate_defect_audibility` wechselt den Status masked → audible (gate_passed False, n_audible_unmasked 1, improvable_types) GENAU DANN, wenn das Modul-Flag AN steht; AUS bleibt bit-identisch (Metadata-Gleichheit, Determinismus) |
| `test_canonical_gate_explicit_off_not_overridden_by_flag` | Explizites `use_bmld=False` kann vom Modul-Flag nicht übersteuert werden |

### 3.1 Testergebnisse — ehrlicher Status

**Die Tests sind geschrieben, aber in DIESEM Turn nicht ausgeführt worden:** Die
Runtime dieses Turns stellt kein Shell-/Exec-Werkzeug bereit (kein Terminal-Tool,
kein MCP-Exec-Server im Katalog). Es wird KEIN Testergebnis behauptet.

Exakte Verifikations-Kommandos (Manager/CI ausführen, Worktree-Root als cwd):

```bash
PY="/media/michael/Software 4TB/Aurik_Standalone/.venv_aurik/bin/python"
"$PY" -m pytest tests/normative/test_audibility_gate_bmld.py -q            # neue Suite (12 Tests)
"$PY" -m pytest tests/unit/test_defect_audibility_gate.py \
        tests/unit/test_hearing_jnd_audibility_gate.py \
        tests/normative/test_audibility_targets.py -q                      # Bestands-Regression Gate/Zielabnahme
"/media/michael/Software 4TB/Aurik_Standalone/.venv_aurik/bin/ruff" check \
        backend/core/dsp/audibility_gate.py backend/core/defect_audibility_gate.py \
        backend/core/music_model_flags.py tests/normative/test_audibility_gate_bmld.py
"$PY" scripts/repo_search.py --before-create tests/normative/test_audibility_gate_bmld.py   # Write-Gate (vor Commit)
```

Erwartung (statisch geprüft, nicht gemessen): Suite deterministisch (§G5 (copilot-instructions.md)),
model-frei (numpy/scipy), Kalibrier-Margen ±3 dB gegen die gemessene MPEG-1-Schwelle.
Ruff: Zeilenlänge ≤ 120, keine unbenutzten Importe — entspricht `pyproject.toml`.

---

## 4. EXAKTE Vorschlagszeile für D-K3-179 (bitte zentral einbuchen)

> **Hinweis:** Diese Zeile ersetzt im Register die bestehende D-K3-179-Zeile in der
> Spalte **Blocker** (Status bleibt `offen`, Klasse `K3` unverändert; Folgeschritt:
> Neu-Sweep 10.15.0 → §4-Sign-off + DRT-8-Volltitel-Messung → erst dann Flip-Entscheidung).

```markdown
| D-K3-179 | **BMLD nur für die Declick-Maskierungs-Abnahme verdrahtet — der Produktions-Defekt-Audibility-Gate kennt keine binaurale Freisetzung (Inventur 2026-12-12, über D-K3-86 hinaus):** `residual_audibility` (masking_model, jetzt BMLD-fähig via D-K3-177) und `defect_audibility(_from_signal)` (audibility_gate.py, MPEG-1-Modell) sind ZWEI getrennte Audibility-Modelle; der Produktionsbericht `defect_residual_audibility` (defect_audibility_gate.py → export_workflow/bridge/bridge_export) nutzt das MPEG-1-Modell und ravelt mono — die EC-Freisetzung (Durlach 1963, NπS0 ≈ 15 dB) erreicht ihn nicht. | K3 | — | `backend/core/dsp/audibility_gate.py`, `backend/core/defect_audibility_gate.py`, `backend/core/export_workflow.py`, `backend/api/bridge_export.py` | offen | **VERDRAHTET 2026-12-12 hinter Flag `use_bmld_audibility` (Default AUS ⇒ bit-identisch):** `canonical_audibility_verdicts` reicht bei Stereo das channels-first-Paar an `defect_audibility_from_signal(use_bmld=…)`; die EC-Freisetzung senkt die Schwelle nur (fail-closed boost=0, Breitband-Cap 6 dB), konservative Regel: der lautere/audiblere Befund gewinnt (mono OR binaural). Klangwirksam ⇒ §4-Sign-off + DRT-8-Volltitel-Messung nach dem Neu-Sweep 10.15.0 (Tier 1, §G15 (copilot-instructions.md)); bis dahin report-only, KEIN Flag-Flip. | `backend/core/dsp/audibility_gate.py`, `backend/core/dsp/interaural_cues.py`, `backend/core/defect_audibility_gate.py`, `backend/core/music_model_flags.py`, `tests/normative/test_audibility_gate_bmld.py`, `scripts/sota_deficit_gate.py` (P3) |
```

---

## 5. FILE_REGISTRY-Zeilen (in `.github/FILE_REGISTRY.md` eingetragen)

```markdown
| tests/normative/test_audibility_gate_bmld.py | ACTIVE | tests/normative | ja | — | Norm-Suite der BMLD-Gate-Integration (2026-12-12, D-K3-179): EC-Freisetzung (Durlach 1963) hinter use_bmld_audibility im Produktions-Defekt-Audibility-Gate — Default AUS bit-identisch (Verdikt-Gleichheit), NπS0-Cap-6-dB-Schwellensenkung mit Verdikt-Flip, N0S0-0-dB, Fail-closed (Mono/3-Kanal/Messfehler), OR-Regel (lauterer Befund gewinnt), kanonischer Status-Wechsel masked→audible nur bei Flag AN, Determinismus §G5 (copilot-instructions.md) |
| backend/core/defect_audibility_gate.py | ACTIVE | backend/core | ja | — | Hörordnung Ebene 2: Hörbarkeits-Gate für Restdefekte (material-/ketten-adaptive JND-Schwelle; ERB-Maskierung zählt als abgedeckt; physical-cap-Typen akzeptiert; Verdict + Report für Lauf-Ende-Metadaten) (2026-09-06); D-K3-179 (2026-12-12): canonical_audibility_verdicts reicht hinter use_bmld_audibility das channels-first-Stereo-Paar an die Gate-Instanz (Default AUS bit-identisch, nur Schwellensenkung) |
| backend/core/dsp/audibility_gate.py | ACTIVE | backend/core/dsp | ja | — | §SOTA-PSY-A1 (2026-09-14): Audibility-Gate — „Ist der Defekt über der Maskierungsschwelle hörbar?“ (Hörordnung §4); defekt-zentrierte Messung (512-Punkt-Hann, ausrichtungsunabhängig) + Masker-Schwelle aus masking_model (75. Perzentil); §V6 (copilot-instructions.md)-fail-open; verdrahtet in phase_01/03; D-K3-179 (2026-12-12): optionales Stereo-Paar + EC-Freisetzung hinter use_bmld_audibility (Default AUS bit-identisch, nur Schwellensenkung, OR-Regel) |
```

---

## 6. Harte Regeln — Einhaltung

- ✅ Kein Flag-Flip: `use_bmld_audibility` bleibt `False` (Default AUS, bit-identisch).
- ✅ Kein Training, keine GPU, keine Voll-Pipeline-/Messläufe (nur synthetische Unit-Feeds definiert).
- ✅ KEINE Änderung an `.github/SOTA_DEFICIT_REGISTER.md` / `.github/WETTBEWERBS_PARITAET.md`
  (nur gelesen; Vorschlagszeile in §4 zur zentralen Einbuchung).
- ✅ Kein git commit.
- ✅ Neue Datei nur mit FILE_REGISTRY-Zeile (§5); `scripts/repo_search.py --before-create`
  konnte mangels Shell-Werkzeug in diesem Turn NICHT ausgeführt werden — Kommando in §3.1 dokumentiert,
  vor dem Commit nachholen.
- ✅ §G5 (copilot-instructions.md) Determinismus: keine Zufallsquellen, rein numpy/scipy, Tests deterministisch.
- ✅ §V6 (copilot-instructions.md): alle BMLD-Pfade fail-closed (0 dB ⇒ Mono-Verdikt), Logging mit Begründung.
