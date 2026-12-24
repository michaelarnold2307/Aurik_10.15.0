# Tiefenanalyse: typische & versteckte Bugs (2026-12-24, read-only)

**Methode:** AST-Scan über `backend/` + `scripts/` (1737 Dateien), projekt-eigener
Anti-Pattern-Scanner (`scan_anti_patterns.py`, §V01), gezielte Greps
(Stereo-Layout, Threading/Globals, Encoding, Division/Log10-Guards, Dither).
**Keine laufenden Prozesse gestört:** keine Commits/Hooks, keine Schreibzugriffe
außer diesem Report (uncommitted bis SWEEP_ENDE).

## 1. Kritisch — §V5-Dither-Pflicht verletzt (5 Stellen, Stimulus-Generatoren)

Nacktes `astype(np.int16)` ohne noise-geformten TPDF-Dither:

| Datei | Zeile |
|---|---|
| `scripts/erstelle_bandlimit_paare.py` | 67 |
| `scripts/erstelle_hoerpaare_amtstraeger.py` | 120, 121 |
| `scripts/erstelle_klassen_paare.py` | 98 |
| `scripts/erstelle_rir_manifest_real.py` | 73 |

**Bewertung:** Alle fünf erzeugen Hörpaar-/Trainings-Stimuli. Die
16-bit-Quantisierung ohne Dither hinterlässt korreliertes LSB-Rauschen
(~ −96 dBFS) in den A/B-Quellen. Der Produktions-Exporter ist sauber
(POW-r-Typ-3 + TPDF-Fallback vorhanden) — nur diese Skripte verstoßen.
**Empfehlung:** `powr_dither`/TPDF vor dem `astype` (Priorität 1 der nächsten
Code-Welle; idealerweise vor der nächsten klassen_paare-Regenerations-Welle —
die Kette-2-Paare vom 2026-12-22-Lauf tragen den Vorbehalt bereits im
Manifest-Generierungsdatum).

## 2. Mittel — §V6-Silent-Failures (20 `except …: pass`-Stellen)

Beispiele: `unified_restorer_v3.py:34789/39033` (Phase-Nummer-Parse, ImportError
„Signatur nicht installiert"), `recovery_checkpoint.py:60`,
`defect_contract_validator.py:164`, `lyrics_guided_enhancement.py:752/826`.
Meist dokumentierte Fallbacks (Optional-Dep/Env-Parse), aber ohne
`logger.warning` — §V6 verlangt Protokoll + Begründung.
**Empfehlung:** Hygiene-Pass: `except … : logger.warning(…)` statt `pass`.

## 3. Mittel — Unseeded `random` in totem Optimizer (§G5-Risiko)

`backend/core/multi_objective_optimizer.py` (78 `random.*`-Aufrufe,
`random.uniform/choice/gauss`) hat **keinen Seed** — und
`get_multi_objective_optimizer()` hat **keinen Aufrufer** (toter Code).
**Empfehlung:** Seed setzen UND Anbindung entscheiden (verdrahten oder
entfernen — §V7: kein toter Optimierungspfad).

## 4. Geprüft und SAUBER (kein Befund)

- `np.random` unseeded: **0** Treffer; bare `except:`: **0**.
- Nicht-ASCII-Dateinamen in getrackten Dateien: **0**.
- Log10-/Divisions-Guards in den adaptiven DSP-Filtern (MMSE-LSA/STSA,
  Wiener, Noise-PSD): `+1e-12`-Epsilons vorhanden.
- `time.time()` (462 Treffer): überwiegend Telemetrie/Monitoring; die
  bekannten perf_counter/time.time-Mismatch-Bugs sind bereits gefixt
  (uv3:42225/44925 dokumentiert). Neucode: `time.monotonic()` bevorzugen.
- Kanal-Index-Zugriffe (`audio[:, 0/1]`, 702 Treffer): konzentriert auf
  Modul-Grenzen (`exporter.py`, `file_import.py`) — Layout-Invariante
  normalisiert dort; der historische `(2,)`-Export-Befund ist gefixt.
- UTF-8/BOM-Hygiene: Pre-Commit-Hook grün (P2-1).

## 5. Versteckte-Bug-Klassen, die NICHT gefunden wurden (Positivbefunde)

- **Kein zweiter Flag-Race:** die Singleton-Muster (`global _instance`) sind
  Set-once-Caches; der Thread-Pool-Race von D-K4-1 ist per `_PHASE07_FLAG_LOCK`
  geschlossen; keine weiteren Pool+Global-Flag-Kombinationen gefunden.
- **Keine Lookalike-Pfade:** 0 nicht-ASCII-Namen (die DEFICIT/DEFIZIT-Episode
  war ein Tippfehler, kein Repo-Defekt).
- **Keine toten Doc-Links:** N12-Ratchet grün.

## 6. Priorisierte Empfehlung für die Code-Welle nach SWEEP_ENDE

1. **Dither-Fix in den 5 Stimulus-Skripten** (V05, vor der nächsten
   klassen_paare-Welle; Pins + Tests analog `powr_dither`-Vertrag).
2. **§V6-Logging-Pass** (20 Stellen, mechanisch).
3. **MultiObjectiveOptimizer: Seed + Anbindungs-Entscheid.**
4. Danach wie geplant: Flag-Paar-Modus (W/UTMOS-§4), Hörbarkeits-Verdrahtung
   (D-K3-186), RT-Budget-Harness (Spec 07 §9).
