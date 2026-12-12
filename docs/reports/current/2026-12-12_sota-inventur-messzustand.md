# SOTA-Messzustand-Inventur — Wohlklang-Sweep & Modul-Audit (Stand 2026-12-12 ~10:30)

Quelle: Worker-Bericht (Messzustand-Wiederherstellung), vollständig als Nachricht geliefert und vom Manager persistiert. Quellenbasis: `scripts/sweep_resume_watchdog.py`, `scripts/wohlklang_system_gate.py`, `scripts/wohlklang_ordnungs_sweep.py`, `scripts/wohlklang_modul_audit.py`, `backend/core/version.py` (= 10.15.0), Altbeleg `2026-12-03_wohlklang_ordnungs_sweep.jsonl`, `docs/SOTA_HANDOVER.md` (Z. 337–347, 566–584), `.github/SOTA_DEFICIT_REGISTER.md` (D-K3-110/159/167, D-K4-16). Keine Prozesse gestartet/gestoppt, keine Messungen.

## 1. Live-Befund (Manager-Beobachtung, 2026-12-12 ~10:30)

- PID 8262: `.venv_aurik/bin/python -B scripts/sweep_resume_watchdog.py --ziel 10 --ausgang docs/reports/current/2026-12-06_wohlklang_ordnungs_sweep.jsonl --max-versuche 30 -- <befehl> scripts/wohlklang_ordnungs_sweep.py --paare 10 --seed 42 --verzeichnis data/wohlklang_sweep_volltitel_20261206 --ausgang docs/reports/current/2026-12-06_wohlklang_ordnungs_sweep.jsonl`
- Sweep-Beleg: 8 Messzeilen, mtime 2026-12-08 15:09, 14344 Bytes.
- GPU (RX 7900 XTX) ~5 % busy; 16 CPU-Kerne; 31 GB RAM, 24 GB frei.
- Untracked: `2026-12-12_wohlklang_modul_audit_basis.jsonl` (6 Zeilen, mtime heute 08:27).

**Ableitungen (Inferenz, gekennzeichnet):**
1. **CPU-only-Lauf:** Startkommando nutzt `.venv_aurik` (CPU-venv) ohne `AURIK_FORCE_CPU=0`; der Sweep setzt per Default CPU (`os.environ.setdefault("AURIK_FORCE_CPU", "1")`, `scripts/wohlklang_ordnungs_sweep.py:46`). GPU ~5 % passt: Sweep rechnet auf CPU, GPU faktisch frei.
2. **Manifest/Korpus/Version unverändert:** Bei Drift bräche der Sweep im Preflight ab (Z. 234–235). 30 Versuche à ~1 min wären nach ~1,5 h mit Exit 3 durch. PID 8262 lebt seit Tagen ⇒ Manifest-Gleichheit gilt inkl. Versions-Match. Direkt verifizierbar per `head -1` auf den Beleg.

## 2. Watchdog `scripts/sweep_resume_watchdog.py`

- **Docstring (Z. 1–14):** Restart-Wrapper; OOM-Befund 2026-12-09 — zwei Abbrüche ohne EXIT-Marker (OOM-Killer bei 99 % RAM), Evidenz unversehrt, weil jede Messzeile erst nach Titel-Abschluss geschrieben wird.
- **Zählung:** `_zaehle_messzeilen()` (Z. 53–68) zählt nur Zeilen ohne `titles`-Key; JSON-Fehler ⇒ 0 (fail-closed).
- **Schleife:** `for versuch in range(1, max_versuche + 1)` (Z. 87). Startbedingung: `fertig < ziel` (8 < 10 ⇒ Start).
- **Ende Erfolg:** `fertig >= ziel` ⇒ "Ziel erreicht", `return 0` (Z. 88–91, 130–133).
- **Ende Fehlschlag:** nach `--max-versuche` (Default 20, Z. 76; live 30) ⇒ `return 3` (Z. 134–137). Start-OSError ⇒ sofort 3 (Z. 116–119).
- **Timeout je Versuch:** `VERSUCHS_TIMEOUT_S = 24*3600` (Z. 49); TimeoutExpired ⇒ "Resume folgt" (Z. 112–117). Wartezeit 60 s (Z. 50, 128).
- **Resume-Sicherheit (gut):** Manifest-Gleichheitsprüfung im Sweep (Version/Titel/Hashes/Seed/Fenster, Z. 232–238), Append je fertigem Titel, Skip fertiger Titel, `logger.exception` je Titel.
- **Schwächen:** (a) kein Lock-/PID-File (zweiter Watchdog = Doppellast); (b) Konfig-Drift verbrennt alle 30 Versuche; (c) kein Fortschritts-Healthcheck innerhalb der 24 h; (d) strukturell: braucht Titel 9/10 je > 24 h CPU, endet jeder Versuch im Timeout (Referenz: CPU-only-Versuch 1 ~18,5 h allein für Titel 1, Handover Z. 347).
- **Zeitlinien-Hypothese (unbestätigt):** GPU-Versuch 3 seit 6.12. 19:33 ⇒ 8 Titel bis 8.12. 15:09; 9.12. zwei OOM-Kills ⇒ Watchdog mit --max-versuche 30; seither ~91 h ≈ 3–4 × 24-h-Zyklen ⇒ vermutlich Versuch ~4–5 von 30. Verifizierbar nur über `/tmp/sweep_watchdog_*.log`.

## 3. System-Gate `scripts/wohlklang_system_gate.py` — Grün-Bedingungen

- **Belegauswahl:** Tages-Glob `docs/reports/current/*_wohlklang_ordnungs_sweep.jsonl`, neuester Dateiname gewinnt (Z. 41, 208).
- **Grün-Kette (alle, sonst Exit 1):**
  1. Manifest Schema `aurik.wohlklang-sweep/3` (Z. 130–136).
  2. `requested_pairs >= 10` und `len(titles) == requested` (MIN_SWEEP_TITLES = 10, Z. 30, 137) + Quell-Hashes, `source_evidence`, `corpus_sha256`, Seed, `aurik_version` (Z. 138–172).
  3. **Versionsbindung:** `manifest["aurik_version"] != AURIK_VERSION` ⇒ rot, Neu-Sweep unter 10.15.0 (D-K3-159, Z. 211–217).
  4. `window_seconds == 0` (Z. 218–219).
  5. **Alle Titel gemessen:** `missing = set(titles) - rows.keys()` (Z. 220–225).
  6. **Zähler → 0:** `sum(violiert) == 0` und `sum(voll_rollback) == 0` (Z. 226–234); jede Zeile intern konsistent (Z. 72–120).
  7. Grün-Meldung: "… 0 Verletzungen, 0 Voll-Rollbacks; keine Gesamtfreigabe" (Z. 235–239).
- **Antwort: 8/10 reicht nicht.** Scheitert an Bedingung 5 (2 ungemessene Titel), unabhängig von der Zeilen-Qualität.

## 4. Modul-Audit-Teilbeleg `2026-12-12_wohlklang_modul_audit_basis.jsonl`

- **Vollständiger Lauf** (`scripts/wohlklang_modul_audit.py`): Default `--paare 10 --seed 42 --fenster 0` (Z. 132–137) ⇒ 10 Titelzeilen + `MODUL_AUDIT_DONE: X Verletzungen, Y Rollbacks` (Z. 208–210). Kein Manifest; Resume nur über `stamm`-Namen (Z. 152–163, 171) — **keine Konfigurations-Gleichheitsprüfung** (Schwäche: still gemischter Beleg möglich).
- **Schema (Skript Z. 113–123):** `stamm`, `rezept`, `material`, `phase_deltas` (flach), `wohlklang_ordnung`, `wohlklang_ordnung_enforcement` (darin genestet `residual_violations`, `events`), `violiert`, `voll_rollback`. Hinweis: Manager-Beobachtung sah diese Felder als Top-Level ⇒ möglicher Skript-Versionsunterschied im Haupt-Checkout; vor Weiterverwendung abgleichen.
- **Einordnung 6 Zeilen:** Entweder bewusster 6-Titel-Lauf (`--paare 6`, wie D-K3-110-Erstbeleg 3.12.) oder unterbrochener 10er-Lauf nach Titel 6. Aus Zeilenzahl allein nicht entscheidbar. Gate-Relevanz: keine (nur Sweep-JSONLs zählen). Nutzen: D-K3-110-/Tier-1-Evidenz.

## 5. Stör-/Sicherheitsliste nächste Stunden (Empfehlungen, nichts ausführen)

**Sicher (rein lesend):** `ps -p 8262` + `ps --ppid 8262`; `wc -l`/`stat`/`head -1` auf Belege; `ls -t /tmp/sweep_watchdog_*.log` + `tail`; `free -g`; Prüfung ob ein `wohlklang_modul_audit`-Prozess läuft. Wichtigste Prüfung: Manifest-`aurik_version` (head -1 des 6.12.-Belegs) vs. `backend/core/version.py` (10.15.0).

**Störend (unterlassen, solange PID 8262 läuft):**
1. Jede parallele CPU-Last (zweiter Sweep, Audit-Fortsetzung, DRT-/Witness-Läufe, Trainings) — RAM-Druck ist der OOM-Kill-Mechanismus.
2. PID 8262/Kind killen, Reboot, Runtime-Neustart.
3. Zweiten Watchdog auf denselben Beleg starten (kein Lockfile).
4. Beleg-JSONL, Korpus-WAVs oder `schadens_manifest.json` anfassen/umbenennen.
5. `AURIK_VERSION` bumpen oder klangwirksame Pipeline-Änderungen committen (bricht Manifest-Gleichheit / D-K3-159-Verfahren).
6. Neue Datei mit Namensmuster `*_wohlklang_ordnungs_sweep.jsonl` ablegen.

**Wann werden CPU/GPU frei?**
- GPU: faktisch jetzt (~5 % busy). Option für den Manager (nicht autonom): Resume der letzten 2 Titel auf GPU (`AURIK_FORCE_CPU=0`, venv_rocm72) wäre manifest-kompatibel (Gerät steht nicht im Manifest) und konsistent mit GPU-Versuch 3; CPU-only braucht ~18,5 h je Titel — ein 24-h-Timeout je CPU-Versuch könnte Titel 9 strukturell nie schaffen (30 Versuche × 24 h Worst-Case).
- CPU: erst nach Watchdog-Ende (Exit 0 oder Exit 3 mit Log-Ursache), Beleg 10/10, Gate grün unter aktueller Version. Erst nach Sweep-Green: Tier-1-Welle (D-K3-167) und D-K3-110-Paar-Ablationen (~105 Messungen). Bei Versions-Drift: kompletter Neu-Sweep unter 10.15.0 als Voraussetzung für alles Weitere.

## 6. Nicht verifiziert (nur live prüfbar)

Tatsächlicher Zustand von PID 8262/Kind; aktueller Zähler/mtime der Belege; Manifest-Version der 6.12.-Datei; Watchdog-Versuchszähler in /tmp-Logs; ob das Modul-Audit heute 08:27 fertig oder abgebrochen ist; RAM-/CPU-Verlauf.
