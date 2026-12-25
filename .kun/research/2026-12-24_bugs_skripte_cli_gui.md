# Tiefenanalyse: Versteckte Bugs in Skripten, CLI und GUI (2026-12-24, read-only)

**Scope:** `scripts/*.py` (+ `scripts/*.sh`), CLI-Einstieg (`cli/`, Root-Launcher
`run_aurik.sh`, `debug_launch.sh`, `install_aurik.sh`, `install_aurik.bat`,
`start_aurik_90.py`), Frontend/GUI (`Aurik10/`, `denker/` stichprobenartig),
Tests (`tests/`). **Ausgeschlossen:** `plugins/_vendor_*`, `models/`, `.venv_aurik`,
`.git`, `data/` — 0 Befunde aus Vendor-Code.
**Methode:** reine Statik (grep/read, keine Langläufe, keine Commits, keine
Dateiänderungen außer diesem Report).

**Abgrenzung (keine Duplikate):** Die in
`docs/reports/current/2026-12-24_tiefenanalyse_bugs.md` gebuchten Befunde
(§V5-Dither in 4 Stimulus-Skripten — gefixt; §V6-except-pass in totem;
unseeded random im totem MultiObjectiveOptimizer) werden hier **nicht**
erneut aufgeführt; sie sind ausschließlich Referenz für die Abgrenzung.

**Zitierdisziplin:** Alle §-Referenzen mit Quelle („§G5 (copilot-instructions.md)“,
„§V4 (copilot-instructions.md)“ usw.) gemäß AGENTS.md §5.

---

## 1. Befundliste

### Klasse 1 — Pfad-Handling / Shell-Aufrufe

#### B1 — `os.system` mit unquotiertem Pfad in Shell (git-Rollback)

**Datei:** `scripts/fix_p6_v2.py:119`

```python
os.system(f"git checkout -- {fp}")  # fp = os.path.join(root, f) aus os.walk("backend/core")
```

**Warum Bug:** `fp` geht unquotiert in eine Shell. (a) Enthält ein Dateiname ein
Leerzeichen (z. B. nach Umbenennung), bricht der Rollback-Befehl entzwei und der
Fix-Versuch bleibt halb angewendet. (b) Dateinamen mit Shell-Metazeichen
(`$`, `` ` ``, `;`, `'`) werden von der Shell interpretiert — Kommando-Injektion
in einem Skript, das Quellcode überschreibt. (c) Selbst ohne Leerzeichen:
`git checkout -- backend/core/x.py` scheitert, wenn das CWD des Aufrufers nicht
das Repo-Root ist (Pfad wird relativ gebaut).
**Schwere:** MITTEL (Dev-Fixer, aber schreibend auf Quellcode).
**Normativ:** Bug-Klasse 1 (Shell-Injection-Risiko); §G5-Reproduzierbarkeit von
Wartungsoperationen.

#### B2 — Ketten-Watchdog: hartkodierter absoluter venv-Pfad + ungequotete Shell-Kommandos

**Datei:** `scripts/ketten_watchdog.py:125` (Kommando-Strings in `KETTEN_CONFIG`,
Zeilen 83–130; Ausführung Zeilen 452–453; `/tmp`-Pfade Zeilen 49–50, 103 ff.)

```python
"cd '" + _REPO + "' && export … PYTHONPATH='" + _REPO + "' && /home/michael/.local/share/aurik/venv_rocm72/bin/python -B train.py …"
…
LOCKFILE = Path("/tmp/ketten_watchdog.lock"); LOGFILE = Path("/tmp/ketten_watchdog.log")
…
cmd = f"{start_cmd} >> {log_pfad} 2>&1; STATUS=$?; echo '{marker}'$STATUS >> {log_pfad}"
subprocess.Popen(["setsid", "nohup", "bash", "-lc", cmd], …)
```

**Warum Bug:** (a) Der Auto-Restart der `vinylnet-retrain`-Kette referenziert einen
**maschinen-spezifischen** absoluten Interpreter (`/home/michael/…`); auf jedem
anderen Rechner/Home stirbt die Kette beim Restart mit „No such file“ — der
Watchdog „repariert“ dann nichts mehr. (b) `_REPO` wird per String-Konkatenation
in einfache Anführungszeichen gesetzt: Leerzeichen im Repo-Pfad sind damit zwar
abgedeckt, aber ein `'` im Pfad bricht den Befehl (bzw. öffnet die Shell) —
`shlex.quote()` wird im selben Modul zwar importiert und für den
Watchdog-eigenen Start benutzt (Zeile 55), für die Ketten-Kommandos aber nicht.
(c) Vorhersagbare `/tmp`-Lock-/Log-Dateien: Kollisionen bei parallelen Läufen,
Symlink-Risiko bei Mehrbenutzersystemen.
**Schwere:** MITTEL.
**Normativ:** Bug-Klasse 1; Robustheit des Mess-/Trainingsbetriebs (AGENTS.md §3,
Workaround-Verbot §V7 (copilot-instructions.md) — der Watchdog soll Ursachen
beheben, nicht auf genau einer Maschine leben).

#### B3 — GPU-Ketten-Shell-Skripte mit hartkodiertem Interpreter

**Dateien:** `scripts/gpu_kette1_welle_c.sh:7`, `scripts/gpu_kette2_matrix_d3.sh:26`,
`scripts/gpu_kette3_k4_rest.sh:14`, `scripts/gpu_kette4_modellkoepfe.sh:19`,
`scripts/gpu_kette5_utmos_f8.sh:21`

```bash
PY=/home/michael/.local/share/aurik/venv_rocm72/bin/python
```

**Warum Bug:** Fünf Trainings-/Mess-Ketten laufen nur auf exakt einem Rechner;
jede Umgebung mit anderem Home/venv-Layout schlägt fehl oder nutzt stillschweigend
einen nicht vorhandenen Interpreter. (Dokumentations-Referenzen auf denselben
Pfad zusätzlich in `scripts/train_df_musik.py:16` und
`scripts/export_singmos_onnx.py:19` — Drift-Risiko.)
**Schwere:** MITTEL.
**Normativ:** Bug-Klasse 1 (hardcodierte absolute Pfade); §G5-Reproduzierbarkeit
„gleicher Input + gleiche Version ⇒ gleicher Output“ ist maschinenabhängig.

#### B4 — argparse-Defaults mit privaten absoluten Pfaden

**Dateien:**

- `scripts/erstelle_aspade_hoerpaare.py:165`
- `scripts/erstelle_klassen_paare.py:209–210`
- `scripts/messe_air_presence_wirkung.py:160`
- `scripts/verify_aspade_declipper_gate.py:149–150`

```python
ap.add_argument("--schaden-dir", default="/home/michael/Musik/schadens_proben_ganz")
ap.add_argument("--clean-dir", default="/home/michael/Musik/k398_quellen")
```

**Warum Bug:** Ein privater Musikordner eines Entwicklers ist Default für
Hörpaar-/Gate-Generatoren. Auf anderen Maschinen liest der Default ins Leere
(oder — schlimmer — ein zufällig existierendes Verzeichnis mit unerwarteten
Inhalten) statt sauber zu scheitern. Stimulus-Generatoren (siehe auch den
Dither-Befund im Vorgänger-Report) erzeugen so potenziell unbemerkt falsche
A/B-Quellen.
**Schwere:** MITTEL.
**Normativ:** Bug-Klasse 1; Evidenz-Pflicht aus
`.github/WETTBEWERBS_PARITAET.md` (AGENTS.md §1/§7) — gepaarte Messungen müssen
auf jeder Maschine dieselben Referenzen treffen.

#### B5 — Hartkodierter `/tmp`-Ausgabepfad

**Datei:** `scripts/measure_all_defects.py:23`

```python
OUT = "/tmp/defect_matrix.json"
```

**Warum Bug:** Absolute, vorhersagbare Ausgabedatei außerhalb des Repos: parallele
Läufe überschreiben sich gegenseitig, mehrere Nutzer kollidieren, Artefakt ist
nicht versionskontrollierbar und überlebt/verschwindet mit `/tmp`-Cleanups.
Gleiche Klasse: `scripts/ketten_watchdog.py` (B2),
`scripts/sweep_resume_watchdog.py:111`,
`scripts/profile_pipeline_hotspots.py:42`, `scripts/fork_site_finder.py:37`
(`FORK_DUMP_DIR`-Default).
**Schwere:** NIEDRIG (Dev-Messung), aber systematisches Muster.
**Normativ:** Bug-Klasse 1.

#### B6 — Windows-Installer erzeugt Verknüpfung auf nicht existierende Datei

**Datei:** `install_aurik.bat:44` (und Bewerbung Zeile 48)

```bat
powershell -Command "=(New-Object -COM WScript.Shell).CreateShortcut('%APPDATA%\Microsoft\Windows\Start Menu\Programs\Aurik.lnk'); .TargetPath='%~dp0run_aurik.bat'; .WorkingDirectory='%~dp0'; .Save()"
```

**Warum Bug:** `run_aurik.bat` existiert **nirgends im Repo** (glob
`**/run_aurik.bat` → 0 Treffer; es gibt nur `run_aurik.sh`). Der
Ein-Klick-Installer meldet „installation complete“ und hinterlässt eine tote
Start-Menü-Verknüpfung plus die Anleitung „double-click run_aurik.bat in this
folder“ — der dokumentierte Windows-Einstiegspunkt ist tot. Der Windows-Start
funktioniert nur über den nicht dokumentierten Weg (`python Aurik10/main.py`).
**Schwere:** MITTEL (funktionaler Defekt im Windows-Installpfad, kein Datenverlust).
**Normativ:** Bug-Klasse 1 (Pfad-Handling); §VI-Startup-Vertrag
(copilot-instructions.md) — dokumentierte Startwege müssen existieren.

#### B7 — `export_guard.py`: `shell=True` mit POSIX-Quoting + Encoding/Validierung

**Datei:** `scripts/export_guard.py:20–28, 35–36, 39, 61, 68`

```python
result = subprocess.run(cmd, cwd=…, shell=True, …)
…
cmd = f'"{sys.executable}" -c {shlex.quote(_snippet)}'
…
with open("metadata.yaml") as f: …          # kein encoding=
with open("export_log.txt", "a") as log: …  # kein encoding=
fmts = ["." + str(x).lstrip(".") for x in meta["formats"]]   # KeyError ungefangen
sr={int(meta['sample_rate'])}                                 # ValueError ungefangen
```

**Warum Bug:** (a) `shlex.quote()` erzeugt POSIX-Quoting (einfache
Anführungszeichen) — unter `cmd.exe` (Windows) sind einfache Quotes keine
Quoting-Zeichen; das `-c`-Snippet würde dort zerstört/anders interpretiert.
Die Shell ist hier unnötig (ein Listen-Aufruf `[sys.executable, "-c", _snippet]`
täte es ohne Shell). (b) Fehlende `encoding="utf-8"`-Angaben brechen auf
cp1252-Locale (Windows). (c) `meta["formats"]`/`sample_rate` werden ohne
Validierung indexiert/konvertiert → nackter KeyError/ValueError statt
verständlicher Fehlermeldung. Die Injection-Fläche selbst ist durch
`!r`/`int()`-Konvertierung weitgehend entschärft.
**Schwere:** NIEDRIG (CI-Helper, Linux-CI).
**Normativ:** Bug-Klassen 1 und 3; §V6 (copilot-instructions.md) — Fallbacks
mit Warnung statt stillem/totem Fehler.

### Klasse 2 — Determinismus (§G5 (copilot-instructions.md))

#### B8 — `hash(str)` als RNG-Seed + `time.time()` im erzeugten Artefakt

**Datei:** `scripts/generate_gp_warmstart_memory.py:403` und `:356`

```python
observations = _generate_observations(material, n=20, rng_seed=hash(material) % (2**31))
…
"ts": time.time() - rng.uniform(3600, 3600 * 24 * 60),  # 1h–60 Tage zurück
```

**Warum Bug:** (a) `hash(str)` ist pro Prozess per `PYTHONHASHSEED` gesalzen —
derselbe Aufruf erzeugt bei jedem Lauf einen anderen Seed ⇒ andere synthetische
Beobachtungen. (b) `time.time()` (Wall-Clock) fließt in die `ts`-Felder des
Warmstart-Memory-Artefakts ein. Ergebnis: das erzeugte GP-Warmstart-Artefakt ist
**nicht bit-reproduzierbar** — „gleicher Input + gleiche Version ⇒ gleicher
Output“ (§G5 (copilot-instructions.md)) ist verletzt, was spätere
Vergleichsmessungen dieses Artefakts entwertet.
**Schwere:** MITTEL.
**Normativ:** §G5 (copilot-instructions.md) — Seeds pro Session, kein
`time.time()` in Entscheidungs-/Erzeugungslogik; Fix: fester Seed pro Material
(z. B. `hashlib.sha256(material.encode()).digest()[:4]`) und feste
Referenz-Zeitstempel oder generierte Offsets.

#### B9 — Unseeded `random`/`np.random` in Trainings-/Stimulus-Generatoren

**Dateien (0 Seed-Treffer je Datei, verifiziert per grep):**

- `scripts/generate_corpus.py` — `import random` (Z. 14), Nutzung Z. 68–180
  (`random.choice/randint/uniform`, `np.random.randn`)
- `scripts/generate_defect_training_data.py` — `import random` (Z. 21),
  Nutzung Z. 137 (`random.shuffle(audio_files)`), 160–264; argparse ohne
  `--seed`-Option (Z. 291 ff.)
- `scripts/train_df_demucs_c.py` — `import random` (Z. 21), Nutzung
  Z. 136, 172, 174, 180, 197, 202 (Start-Frames, Noise-Choice, SNR) —
  DataLoader-Augmentierung
- `scripts/train_bw_v4.py` — `import random` (Z. 3), Nutzung Z. 50, 54
**Warum Bug:** Vier Trainings-Daten-/Korpus-Generatoren ziehen Zufall **ohne
Seed**. Trainingsläufe und Korpus-Erzeugung sind damit nicht reproduzierbar:
derselbe Aufruf liefert andere Stimuli/Augmentierungen, Checkpoint-Vergleiche
und DRT-Evidenzen (`.github/specs/26_defekt_reparatur_trainingsvertrag.md`)
werden unvergleichbar. Das ist die **Skript-Ebene** der im Vorgänger-Report nur
für den totem Optimizer gebuchten Klasse („unseeded random in totem“) — dort
gefixt, hier noch offen.
**Schwere:** MITTEL.
**Normativ:** §G5 (copilot-instructions.md) „Seeds pro Session“; DRT-16
Reproduzierbarkeits-Pflicht (AGENTS.md §7).

#### B10 — Output-Dateiname aus Wall-Clock

**Datei:** `scripts/continuous_deep_analysis.py:331`

```python
result_file = Path(output_dir) / f"analysis_{Path(audio_path).stem}_{mode}_{int(time.time())}.json"
```

**Warum Bug:** Der Artefaktname hängt von der Wanduhr ab: zwei identische Läufe
erzeugen verschiedene Dateien (gleiche Klasse: `scripts/debug_frontend_launch.py:26`,
`scripts/real_world_validation_phase2.py:43–44`). Nachgelagerte Auswertungen
finden keinen stabilen Pfad; `--realtime`-Monitore akkumulieren unbegrenzt
Zeitstempel-Dateien. Determinismus-freundlich wäre ein deterministischer
Name (Stem + Modus) oder geordneter Index.
**Schwere:** NIEDRIG.
**Normativ:** §G5 (copilot-instructions.md) (Ausgabepfade als Teil des
Artefakt-Vertrags).

### Klasse 3 — Robustheit / Fehlerpfade

#### B11 — `calibrate_mushra_cv.py`: positionsbasierte `sys.argv`-Indexierung (IndexError/Fehlwert)

**Datei:** `scripts/calibrate_mushra_cv.py:158–159`

```python
k = int(sys.argv[2]) if "--k" in sys.argv else 5
alpha = float(sys.argv[4]) if "--alpha" in sys.argv else 1.0
```

**Warum Bug:** (a) `python calibrate_mushra_cv.py --alpha 0.5` →
`"--k" not in sys.argv` ⇒ `k=5`, aber `"--alpha" in sys.argv` ⇒
`float(sys.argv[4])` → **IndexError** (argv hat nur 3 Einträge). (b)
`--k` ohne Wert → IndexError. (c) Der Wert wird **per Position** gelesen
(`argv[2]`/`argv[4]`), nicht per Nachbar-Position: `--alpha 0.5 --k 10` liest
für `k` den Wert von `--alpha` (0.5 → `int("0.5")` → ValueError). Drei
unterschiedliche Fehlerbilder aus einem Anti-Pattern.
**Schwere:** MITTEL.
**Normativ:** Bug-Klasse 3 (argparse-Fehlerpfade); der Kalibrierungs-Output
speist die MUSHRA-Kalibrierungskette (Hörordnung, AGENTS.md §1/§3).

#### B12 — `cli/aurik_cli.py`: Flag-Werte verschmutzen den Positional-Fallback

**Datei:** `cli/aurik_cli.py:769–774`

```python
# Positional Fallback: nur Nicht-Flag-Argumente verwenden
positional = [a for a in args if not a.startswith("-")]
if input_file is None and len(positional) >= 1:
    input_file = positional[0]
if output_file is None and len(positional) >= 2:
    output_file = positional[1]
```

**Warum Bug:** Der Parser konsumiert Flag-Werte über `skip_next` (Z. 672 ff.),
entfernt sie aber **nicht** aus `args`. Werte von `--bit-depth`, `--output-sr`,
`--mode`, `--album` landen deshalb im Positional-Fallback:

```
aurik_cli --bit-depth 16 lied.wav ausgabe.wav
→ positional = ["16", "lied.wav", "ausgabe.wav"] → input_file = "16"
aurik_cli --mode Restoration lied.wav ausgabe.wav
→ input_file = "Restoration"
```

Ergebnis: falsche Datei wird geladen (oder scheinbar unmotivierter
„Datei nicht gefunden“-Fehler), obwohl die Argumentliste intuitiv gültig ist.
Verstärkend: Der einzige CLI/GUI-Paritätstest
(`tests/normative/test_cli_gui_output_parity.py`) ruft die **Denker-Ebene**
direkt auf, nie `cli/aurik_cli.py::main()` — die gesamte handgeschriebene
Argparse-Schicht der CLI ist ungetestet (siehe B18).
**Schwere:** MITTEL (funktionaler CLI-Bug; kein Datenverlust, aber
Fehlbedienungs-Falle an der Benutzeroberfläche).
**Normativ:** CLI/GUI-Funktionsgleichheit (AGENTS.md §3); §V4-Kontext
(copilot-instructions.md).

#### B13 — `gepaarte_messung.py`: ungeschützter `sys.argv`-Zugriff + nicht-atomarer JSON-Write

**Datei:** `scripts/gepaarte_messung.py:61–63, 74–83`

```python
pfad = sys.argv[1]
ausgang = sys.argv[2]
…
with open(ausgang, "w", encoding="utf-8") as f:
    json.dump({"delta_musik_mos": …, "delta_defektlast": …, "ueberrestauration": …}, f)
```

**Warum Bug:** (a) Ohne Argumente: nackter `IndexError`-Traceback statt
Usage-Hinweis. (b) `json.dump` schreibt direkt auf die Zieldatei: Abbruch
(Timeout der aufrufenden Kette) hinterlässt **teilgeschriebenes JSON**, das der
Konsument (Ketten-Auswertung) als korrupte Messung liest oder das die Kette als
„fertig“ fehldeutet. Atomic-Idiom (tmp + `os.replace`, wie bereits in
`cli/aurik_debug.py:295–299` vorbildlich umgesetzt) fehlt hier.
**Schwere:** NIEDRIG (Kind-Prozess mit kontrollierter Aufrufstelle), aber
Muster für Mess-Artefakte.
**Normativ:** Bug-Klasse 3; §G5-Reproduzierbarkeit von Messbelegen.

#### B14 — GUI/CLI: `open()` ohne `encoding="utf-8"` + nicht-atomare JSON-Schreibvorgänge

**Dateien:**

- `Aurik10/core/session_memory.py:43` (`open(SESSION_PATH)`), `:69`
  (`open(SESSION_PATH, "w")` + `json.dump(data, f, indent=2)` in `_save()`)
- `Aurik10/core/expert_mode.py:48` (`open(EXPERT_CONFIG_PATH)`), `:58`
  (`open(EXPERT_CONFIG_PATH, "w")` + `json.dump` Z. 61)
- `cli/aurik_cli.py:602–603` (`open(mapping_path, "w")` + `json.dump` der
  ABX-Mapping)
**Warum Bug:** (a) Die Dateien enthalten Benutzer-Pfade/Metadaten mit Umlauten
und UTF-8-Zeichen; unter Windows (Zielplattform: `install_aurik.bat`,
`Aurik10.spec`) ist das Locale-Default cp1252 → `UnicodeEncodeError` beim
Schreiben oder Mojibake beim Lesen. `session_memory.py` speichert bei **jedem**
Ergebnis (`add_result` → `_save()`). (b) Nicht-atomarer `json.dump`: ein
Absturz/Force-Quit mitten im Schreiben lässt `session_memory.json` truncated
zurück — der nächste Start fällt in den `except Exception:`-Pfad (Z. 55, nur
`logger.debug`) und die komplette Verlaufshistorie des Nutzers ist still weg.
Vorbildlich dagegen: `cli/aurik_debug.py:342` (mit encoding) und
`scripts/hoersitzung.py` (alle Writes mit `encoding="utf-8"`).
**Schwere:** MITTEL (GUI-Nutzerzustand, Windows-relevant).
**Normativ:** Bug-Klasse 3 (Encoding, atomare Schreibvorgänge);
§V6 (copilot-instructions.md) — stiller Zustandsverlust ohne sichtbare Warnung.

### Klasse 4 — Bridge-Vertrag (§V4 (copilot-instructions.md))

#### B15 — `cli/aurik_debug.py` umgeht die Bridge beim Audio-Import

**Datei:** `cli/aurik_debug.py:69`

```python
from backend.file_import import load_audio_file

payload = load_audio_file(path, do_carrier_analysis=False)
```

**Warum Bug:** Der kanonische Weg ist `backend.api.bridge.get_load_audio_fn()`
(existiert: `backend/api/bridge_audio.py:173`; exportiert in
`backend/api/bridge.py:114/359`) — und die GUI nutzt ihn
(`Aurik10/ui/modern_window.py:80`). Der Debug-CLI-Pfad importiert das
Backend-Modul direkt. Heute ist das funktional identisch (der Bridge-Wrapper
reicht die Funktion unverändert durch), aber der Vertrag lautet „CLI und GUI
rufen die gesamte Verarbeitung ausschließlich über `backend/api/bridge.py` auf“
(AGENTS.md §3): Ändert die Bridge später Import-Verhalten (Normalisierung,
Layout-Fix, Cache), divergiert der Debug-CLI-Pfad still. (Der zweite Import
`cli/aurik_debug.py:311` aus `backend.api.debug_api` liegt in `backend/api`
und ist damit buchstabenkonform — nur beobachtet, kein Befund.)
**Schwere:** MITTEL (Vertragsverletzung mit Divergenz-Risiko, heute latent).
**Normativ:** §V4 (copilot-instructions.md) Bridge-Verbot;
CLI/GUI-Funktionsgleichheit (AGENTS.md §3).

### Klasse 5 — Test-Blind-Spots

#### B16 — FAD-Gate dauerhaft geskippt UND inhaltlich eine Attrappe

**Datei:** `tests/normative/test_fad_gate.py:15` (sowie Z. 21–33)

```python
@pytest.mark.skipif(True, reason="Requires --run-heavy-tests flag")
class TestFADGate:
    def test_fad_threshold(self):
        fad_value = 0.15  # Simuliert
        threshold = 0.30
        assert fad_value < threshold, f"FAD {fad_value} exceeds threshold {threshold}"

    def test_fad_embedding_shape(self):
        embedding = np.random.randn(1, 2048).astype(np.float32)
        assert embedding.shape == (1, 2048)
```

**Warum Bug:** Doppelter Blind-Spot. (a) `skipif(True, …)` ist eine **literale
Wahr-Bedingung**: der im Grund genannte `--run-heavy-tests`-Flag wird nie
geprüft, der Test kann nie laufen — dauerhaft geskippt ohne wirksamen
Aktivierungsweg. (b) Selbst entskippt prüft der Test nichts Reales: FAD-Wert und
Embeddings sind handgesetzte/`randn`-Attrappen; eine echte
FAD-Verschlechterung der Pipeline würde nie erkannt. Das FAD-Gate aus
Spec 07 §7.8 ist damit faktisch unenforced, ohne dass die Suite das sichtbar
macht (Skip zählt als „ok“).
**Schwere:** MITTEL.
**Normativ:** Spec 07 §7.8/§9 (`.github/specs/07_quality_and_tests.md`);
Test-Blind-Spot-Klasse (Attrappen-Asserts, Dauer-Skip).

#### B17 — `tests/onnx_skip/` dauerhaft von der Kollektion ausgeschlossen

**Datei:** `pytest.ini:2–3`

```ini
addopts = --ignore=tests/onnx_skip
norecursedirs = … tests/onnx_skip
```

**Warum Bug:** Beide ONNX-Runtime-Testdateien
(`tests/onnx_skip/test_onnx_runtime.py`,
`tests/onnx_skip/test_onnx_advanced.py`) sind per `--ignore` **und**
`norecursedirs` dauerhaft von der Suite ausgeschlossen — ihr eigener
`pytest.skip(…, allow_module_level=True)` ist damit redundant, und es gibt
keinen dokumentierten Weg, sie regulär (z. B. per `-k` oder Marker) laufen zu
lassen, ohne `addopts` zu überschreiben. Der ONNX-CPU-Fallback-Pfad — nach
§III.9 (copilot-instructions.md) der erlaubte Paritäts-Referenzpfad für die
GPU-EP-Entscheidung — hat damit **keine** laufende Testabdeckung; Quarantäne
ohne Auslauf-Kriterium.
**Schwere:** NIEDRIG (bewusste Quarantäne), aber dokumentationswürdiger
Blind-Spot.
**Normativ:** §III.9 (copilot-instructions.md); AGENTS.md §7
(`tests.instructions.md`).

#### B18 — CLI/GUI-Paritätstest deckt die CLI-Eingangsschicht nicht ab (Beobachtung)

`tests/normative/test_cli_gui_output_parity.py` ist methodisch gut (CPU-gepinnt,
deterministisches Signal, Toleranzen 1e-5, Dokumentation der Formen), prüft aber
**nur die Denker-Ebene** — weder `cli/aurik_cli.py::main()` noch die
argparse-Schicht. Genau deshalb bleibt B12 (Positional-Fallback) unsichtbar.
Empfehlung: ein schlanker Unit-Test für `main()`-Argumentparsing
(tmp_path + monkeypatch des Bridge-Aufrufs) als Ergänzung.

---

## 2. Geprüft und sauber (ausgeführte Checks mit Zähl-Beleg)

| Check | Ergebnis |
|---|---|
| `os.system(` | scripts: **1** (B1, `fix_p6_v2.py:119`); cli: **0**; Aurik10: **0**; denker: **0** |
| `shell=True` | scripts: **1** (`export_guard.py:23`, B7 — Injection durch `!r`/`int()` entschärft); cli: **0**; Aurik10: **0** |
| `os.popen` | **0** Treffer (scripts/cli/Aurik10) |
| `subprocess` mit String-Befehl | `onnx_export_stepwise.py:226–258` (Allowlist-Validierung, fail-closed) und `train_job_runner.py:161–218` (`_validate_cmd`-Schema, `bash -lc` nur für geprüftes Resume-Idiom, Prozessgruppen-Kill mit SIGTERM→SIGKILL) — **sauber, vorbildlich gehärtet** |
| `subprocess` mit Listen | `paritaet_ganzsong_chunked.py:172–189` (Liste + `tempfile` + Timeout), `external_benchmark_ffmpeg.py:118–134`, `release_candidate_pipeline.py:379–393`, `export_all_musik_models.py:33–38`, `build_sgmse_hoerprobe_3weg.py:280`, `frontend_with_analysis.py:71–103`, Aurik10 (`xdg-open`/`open`/`explorer` nur als Listen) — **sauber** |
| Launcher-Shell-Skripte | `run_aurik.sh`, `debug_launch.sh`, `install_aurik.sh` (Root), `start_aurik_90.py`: Variablen konsequent gequotet (`"$SCRIPT_DIR"`, `"$VENV_PYTHON"`, `"$@"`, `cd "$SCRIPT_DIR"`) — **Leerzeichen im Repo-Pfad überleben**; einzige Ausnahme `scripts/install_aurik.sh:192` (SC2086, `$EXTRA_INDEX` mit festen, leerzeichenfreien Werten, dokumentiert) |
| Hardcodierte `/home/…`-Pfade | cli: **0**; Aurik10: **0**; scripts: **14** Treffer (B2–B4; Rest in Docstrings) |
| Hardcodierte `/tmp`-Pfade | scripts: **≈30** Treffer (B2/B5 + dokumentierte Log-Pfade) |
| Unseeded `random`/`np.random` | nur die **4** in B9 genannten Dateien (0 Seed-Treffer je Datei); alle anderen Treffer (z. B. `beleg_identity.py:256–257`, `ab_harness.py:68` mit `random.Random(seed)` + `--seed required`, `prepare_*`, `train_*`-Skripte) — **geseedet** |
| `time.time()`/`datetime.now()` | scripts: >100 Treffer, davon **alle** Instrumentierung/Logging/Timestamps; kein Treffer als Seed/Entscheidungsinput (Deckungsgleich mit der Regel in `scripts/gebote_verifier.py:442–471`); denker/: **0** Treffer für `random.*`/`time.time()` |
| Einzeilige `except …: pass` | scripts: **0** Treffer (Multiline-Fälle in GUI dokumentiert mit `exc_info=True`, z. B. `session_memory.py:54–56`, `expert_mode.py:53–55`) |
| Unsorted `glob`/`listdir` | Stichprobe 60 Treffer: durchgängig `sorted(...)` — **kein** unsortierter Fund |
| `open()` ohne `encoding` | cli/Aurik10: die in B14 genannten 5 Stellen; `scripts/hoersitzung.py`: **0** (alle mit `encoding="utf-8"`); `cli/aurik_debug.py`: **0** |
| Bridge-Importe (§V4) | `cli/aurik_cli.py`: **4/4** über `backend.api.bridge`; Aurik10: **alle** Treffer über `backend.api.bridge` (einzige Ausnahme: B15); denker: backend.core-Direktimporte erlaubt (§V4-Ausnahme Denker) |
| Dauer-Skips | `skipif(True, …)`: **1** (`test_fad_gate.py:15`, B16); restliche Skips haben echte Bedingungen/Gründe (`conftest.py:113/318/342/392`, Env-Gates wie `AURIK_GUI_CLI_FULL_E2E`) |
| Vendor | **0 Befunde** aus `plugins/_vendor_*`/`models/` — Scope eingehalten |

**Positiv-Befunde zur Härtung (keine Bugs, Referenz für die Code-Welle):**

- `train_job_runner.py` und `onnx_export_stepwise.py` sind Musterbeispiele für
  Command-Injection-Schutz (Schema-/Allowlist-Validierung, `shell=False`).
- `paritaet_ganzsong_chunked.py` zeigt das korrekte Kindprozess-Idiom
  (Liste + tempdir-Protokoll + Timeout + Returncode-Prüfung).
- `cli/aurik_debug.py:293–299` zeigt das korrekte Atomic-Write-Idiom
  (tmp + `replace` + Cleanup) — genau dieses Muster fehlt in B13/B14.
- `ab_harness.py`, `hoersitzung.py`, `run_aurik.sh`, `debug_launch.sh` sind in
  ihren Klassen sauber (Seeds, Encoding, Quoting).

---

## 3. Priorisierte Empfehlungen (für die nächste Code-Welle)

1. **B12 (CLI-Argparse)** + B11 + B13: handgeschriebene Parser auf
   `argparse` umstellen oder mindestens Flag-Werte beim Positional-Fallback
   herausfiltern; danach Unit-Tests für `main()` (schließt B18).
2. **B9/B8 (Determinismus der Generatoren):** `--seed`-Optionen + feste Seeds
   (bei B8: SHA256-basierter Seed statt `hash()`), damit Trainings-/Hörpaar-
   Artefakte reproduzierbar werden — direkt vor der nächsten
   klassen_paare-Welle.
3. **B2–B4 (absolute Pfade):** `PY`-Zeilen in den gpu_kette-Skripten auf
   `"$(dirname "$0")/../.venv_…"` bzw. Env-Variablen umstellen; argparse-Defaults
   auf repo-relative Pfade.
4. **B14:** `encoding="utf-8"` + Atomic-Write in `session_memory.py`/
   `expert_mode.py`/`aurik_cli.py` (Windows-Zielplattform).
5. **B15:** `cli/aurik_debug.py:69` auf `bridge.get_load_audio_fn()` umstellen.
6. **B16/B17:** FAD-Gate entweder mit echtem FAD (Modell-lazy, `--run-heavy-tests`
   als echte Bedingung) aktivieren oder als nicht-enforced dokumentieren;
   ONNX-Quarantäne mit Auslauf-Kriterium versehen.
7. **B1/B7:** `os.system` → `subprocess.run(["git", "checkout", "--", fp])`;
   `export_guard.py` auf `shell=False`-Listen umstellen.

**Schwere-Verteilung der 17 nummerierten Befunde:** 0× KRITISCH, 12× MITTEL,
5× NIEDRIG. Es wurde keine Schwachstelle mit unmittelbarem Datenverlust oder
sicherheitskritischer, von außen erreichbarer Injection gefunden; die Befunde
sind Qualitäts-/Reproduzierbarkeits- und Portabilitäts-Defekte, die aber
mehrere normative Verträge (§G5, §V4, CLI/GUI-Funktionsgleichheit, Spec 07)
berühren und vor der nächsten Mess-/Trainingswelle zu beheben sind.
