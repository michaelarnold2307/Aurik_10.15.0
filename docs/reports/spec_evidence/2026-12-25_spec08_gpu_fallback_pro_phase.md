# Spec-Evidenz: GPU-Fallback pro Phase statt Sitzungs-Sperre (Spec 08 §9)

## Befund (2026-12-24/25)

Die Spec 08 §9 schrieb die automatische „Session-Deaktivierung nach 3 Fehlern“
für GPU-Fehler vor (`report_gpu_error()` → Plugin dauerhaft auf CPU bis zum
Prozessende). User-Entscheid 2026-12-24/25: Das ist nicht intelligent — jede
Phase muss erneut prüfen, ob sie über GPU laufen kann; ein Fehler degradiert
nur die laufende Phase. Die Code-Änderung (Commit `d0759db3`) hat die
Sitzungs-Sperre in `report_gpu_error()` und `mark_ort_gpu_unsupported()`
entfernt (Telemetrie + VRAM-Freigabe + Warnung „nächste Phase prüft erneut“);
die Environment-Deaktivierung durch die Startup-Probe (ROCm/ONNX defekt =
Hardware-/Treiber-Realität) bleibt erhalten. Die Spec wird 1:1 an diesen
Stand angeglichen (Spec > Code > Kommentar).

## Evidenzblock

- Spec-Datei: `.github/specs/08_architecture_and_distribution.md`
- Abschnitt: Spec 08 §9 „Invarianten“ — Bullet „Jeder GPU-Fehler → report_gpu_error()“ ersetzt
- Aenderungstyp: Sonstiges — Regeltext-Angleichung an den Code; kein Schwellwert, keine Signalverarbeitung, keine Flag-Änderung
- Alte Regel: Jeder GPU-Fehler → `report_gpu_error()` → automatische Session-Deaktivierung nach 3 Fehlern (Plugin bis Prozessende CPU-only); Kernel/Provider-Inkompatibilität sperrte sofort.
- Neue Regel: Jeder GPU-Fehler → `report_gpu_error()` → Telemetrie + VRAM-Freigabe + CPU nur für die laufende Phase; keine Sitzungs-Sperre — jede Phase prüft erneut, ob sie über GPU laufen kann. Nur die Startup-Probe (ROCm/ONNX defekt = Hardware-/Treiber-Realität) darf alle Heavy-Plugins für die Prozesslebensdauer auf CPU legen.
- Hypothese: Ein einmaliger, harmloser GPU-Fehler (z. B. kurzzeitiger VRAM-Mangel durch einen parallelen Prozess) darf den Rest der Sitzung nicht dauerhaft degradieren; die nächste Phase hat realistische Chancen, wieder auf GPU zu laufen, und genau das soll versucht werden. Deterministische Treiberdefekte sind bereits über die GPU-Registry (§III.9 (copilot-instructions.md), gpu_model_registry „cpu“-Verdicts) statisch auf CPU gepinnt und treffen den Laufzeitpfad nicht.
- Referenzen/Standards: Spec 08 §9 Invarianten; §III.9 (copilot-instructions.md) ONNX-EP-Paritätspflicht; §V6 (copilot-instructions.md) Fallback mit Warnung; §V7 (copilot-instructions.md) Workaround-Verbot (Ursache statt Symptom — die Sperre war ein Symptom-Workaround); User-Entscheid 2026-12-24/25.
- Datensaetze/Szenarien: Unit-Simulation des Managers (ROCm-Manager-Fixture, `_make_manager_with_gpu`/`_make_manager_rocm`): 3 aufeinanderfolgende Laufzeitfehler, Kernel/Provider-Inkompatibilitäts-Hinweis, `mark_ort_gpu_unsupported`, VRAM-Freigabe, Status-Summary, Environment-Sperre via `_gpu_disabled_plugins`.
- Umfang (n): 122 Tests bestanden, 1 übersprungen (`tests/unit/test_ml_device_manager.py`, `tests/unit/test_ml_device_manager_amd.py`); 6 Tests auf die neue Semantik umgestellt.
- Primarmetrik: Provider-Entscheidung nach Fehlern (GPU-Provider wieder verfügbar vs. CPU-only), Fehlerzähler, VRAM-Budget, Status-Summary-Inhalt.
- Effektstaerke: N/A — Regeltext-/Verhaltensänderung der Gerätewahl ohne Klangmetrik.
- 95 %-CI: N/A — deterministische Unit-Tests ohne Stichprobenstatistik.
- Signifikanztest + p-Wert: N/A — keine Hörstudie, kein Modellvergleich.
- Seed(s): N/A — deterministische Gerätewahl ohne Zufall.
- Commit: `d0759db3` (Code + Tests); diese Spec-Angleichung folgt im selben Push.
- Skript/Befehl: `.venv_aurik/bin/python -m pytest -q tests/unit/test_ml_device_manager.py tests/unit/test_ml_device_manager_amd.py`
- Artefaktpfade: `backend/core/ml_device_manager.py`; `tests/unit/test_ml_device_manager.py`; `.github/specs/08_architecture_and_distribution.md`
- Risiko fuer P1/P2: Verhalten geändert — nach einem GPU-Fehler wird die GPU in der nächsten Phase erneut versucht. Deterministisch defekte Kernel sind über die Registry statisch auf CPU gepinnt; für neue, unbekannte Defekte entsteht pro Phase maximal ein begrenzter Inferenz-Timeout (bestehender Phase-Timeout) statt einer einmaligen Sitzungs-Sperre. Kein Einfluss auf das Audiosignal selbst (gleicher Rechenweg, anderes Gerät).
- Risiko fuer Artefakte: Keines — deterministische Kerne und Paritäts-Verdicts bleiben unverändert; die Bit-Identität zwischen GPU/CPU-Pfaden ist über §III.9 (copilot-instructions.md) abgesichert.
- Bekannte Unsicherheiten: Die Verhaltenswirkung bei unbekannten Treiberdefekten (Wiederholung des Timeouts pro Phase) ist statisch abgeschätzt, nicht an echter defekter Hardware gemessen; die GPU-Registry-Verdicts decken die sechs bekannten ORT-ROCm-Kernel-Defekte ab.
- Rollback-Kriterium: Rücknahme, falls ein nachhaltig defekter GPU-Pfad den Sweep/Batch messbar verlangsamt (Stall-Schleife pro Phase) und die Registry-Pin-Nachführung das nicht behebt; Gegenbeispiel = gemessener Stall ohne Registry-Eintrag.
- Entscheidung: umgesetzt — Code (`d0759db3`) und Spec 08 §9 auf die neue Regel gebracht; User-Entscheid 2026-12-24/25.
- Maintainer Sign-off: Michael Arnold (User-Entscheid im Chat 2026-12-24/25 — „Es muss eine intelligente Prüfung bei jeder Phase erfolgen“)
- Datum: 2026-12-25
