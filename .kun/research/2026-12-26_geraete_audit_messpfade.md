# Geräte-Wahl-Audit Mess-/Verifikations-/Hilfs-Pfade (2026-12-26)

READ-ONLY-Audit. Worker-Bericht vom 2026-12-26 (Worktree tws_piwxao0qdp51, Start 6dd94754cba7), vom Manager 1:1 persistiert und stichprobenverifiziert (messe_kanalsatz_ab.py:247 FORCE_CPU ✓).

Referenzregel D-K3-187: GPU je Vorgang wo Performance bringt; CPU bleibt wo gleichwertig/schneller; AURIK_FORCE_CPU=1/true/yes = globaler CPU-Stopp (gpu_model_registry.py:99-101); 180-min-Stall-Fallback je Lauf; `geraet` je Messzeile.

**Gesamturteil: Kein Verstoß gefunden.** Der Sweep ist modellhafter Umsetzer der Regel. Eine echte Lücke (M9-Gate), mehrere geringfügige Etikett-/Doku-Diskrepanzen. UI/Startup korrekt.

## Inventur (Auszug; vollständige Zeilen im Worker-Report)

| Skript/Pfad | Mechanismus | Default | Klassifikation |
|---|---|---|---|
| wohlklang_ordnungs_sweep.py | --geraet gpu\|cpu (Z. 213-217, Default gpu); _geraet_anwenden Z. 54-62; geraet je Messzeile Z. 355 | gpu | GPU-first ✓ (Vorbild) |
| ablate_studio2026.py | Env-only _geraet_aus_env() Z. 174-183; geraet je Messzeile Z. 246 | gpu | GPU-first ✓; Lücke L2 (Parsing nur „1") |
| messe_kanalsatz_ab.py | Hart FORCE_CPU setdefault Z. 247, 342 | cpu | CPU-korrekt ✓ (A/B-Referenz-EP); Lücken L3/L4 |
| sweep_resume_watchdog.py | keiner (erbt Env) | erbt | geräte-neutral; Lücke L5 (Doku) |
| verify_utmos_musik_gate.py | --device cuda\|cpu (Z. 205-207, Default cuda); device im Beleg Z. 267 | cuda | GPU-first ✓ (Vorbild) |
| verify_m9_gate.py | hart ONNX-CPU (Z. 91-106) | cpu | **Lücke L1** (MuQ-MuLan-Kern vorhanden, keine GPU-Option) |
| verify_cantus_gate.py | hart CPU, begründet (Z. 101-111, Kern ausgeschlossen) | cpu | CPU-korrekt ✓; Lücke L4 |
| verify_f9_identity_gate.py | CPU-only fail-closed (Abbruch bei GPU-Sicht, Z. 140-142) | cpu | CPU-korrekt ✓ (Trainingsketten-Schutz); L4/L9 |
| verify_flashsr_d3_gate.py / verify_bigvgan_d3_gate.py | CPU-Guards (143-152 / 100-110) | cpu | CPU-korrekt ✓; L4/L9 |
| verify_witness_kopf_gate.py | CPU hart (kleine Modelle, map_location="cpu") | cpu | CPU-korrekt ✓; L4 |
| verify_aspade_declipper_gate.py | CPU per ONNX-§III.9 | cpu | CPU-korrekt ✓; L4 |
| Aurik10/main.py | GPU-Detection im Hauptthread vor ModernMainWindow (Z. 572-587); Smoke setdefault FORCE_CPU (Z. 436-437) | GPU (Fallback CPU) | korrekt ✓ |
| run_aurik.sh | GPU-venv bei !FORCE_CPU && GPU-Python && /dev/kfd (Z. 86-108) | GPU-venv | korrekt ✓; Lücke L6 (nur „1") |
| cli/aurik_cli.py, modern_window.py, start_aurik_90.py | kein Geräte-Code | — | geräte-neutral ✓ |
| setup_gpu.sh / detect_gpu_capabilities.py / onnx_gpu_compat_scan.py / nvidia_gpu_selftest.py | Diagnose/Setup; Scan setzt „cpu, wenn GPU nicht strikt schneller" maschinell durch | — | nur-Diagnose (regelkonform) |
| model_artifact_probe.py / model_inventory.py | keine Inferenz | — | geräte-irrelevant |

## Lückenliste

- **L1 (Mittel):** verify_m9_gate.py:91-106 — MuQ-MuLan-Gate hart ONNX-CPU ohne --geraet, obwohl der paritätsverifizierte Torch-ROCm-Kern (Produktionspfad) verfügbar ist. → --geraet gpu|cpu (Default gpu, Sweep-Muster); falls CPU-Referenz gewollt: begründen + geraet-Feld.
- **L2 (Gering):** ablate_studio2026.py:177-183 —_geraet_aus_env kennt nur „1", force_cpu_requested kennt 1/true/yes → bei „true" läuft CPU, Messzeile sagt „gpu". Parsing angleichen.
- **L3 (Gering):** messe_kanalsatz_ab.py:247/342 — kein geraet-Feld im Beleg; setdefault-Semantik undokumentiert; Entscheidung an 2 Stellen dupliziert.
- **L4 (Gering):** Belege von m9/witness/cantus/aspade/f9/flashsr/bigvgan ohne geraet/device-Feld — Geräte-Wahl nicht auditierbar (Vorbilder: utmos Z. 267, ablate Z. 246, Sweep Z. 355).
- **L5 (Gering):** sweep_resume_watchdog.py:29 — Docstring-Beispiel FORCE_CPU=1 statt --geraet cpu (Stand vor 2026-12-23).
- **L6 (Gering):** run_aurik.sh:92 — FORCE_CPU-Check nur „1", nicht 1/true/yes.
- **L7 (Info):** run_aurik.bat:2-4 — Kommentar „GPU-Detection im Hauptthread" trifft auf CLI-Start nicht zu.
- **L8 (Info):** debug_launch.sh:26 — fest CPU-venv, undokumentiert.
- **L9 (Info):** f9/flashsr/bigvgan-Guards: auf GPU-Hosts nur mit CUDA/HIP_VISIBLE_DEVICES="" lauffähig — nach Kette-Ende prüfen, ob GPU-Option (utmos-Muster) sinnvoll wird.

## Offene Produktfragen

A) Sollen Vergleichs-Gates (kanalsatz, cantus, m9) dauerhaft CPU-Referenz bleiben, auch ohne laufende Trainingskette? Wenn ja: explizite Regel + geraet:"cpu"-Feld, sonst GPU-Option.
B) `geraet` additiv ins Schema aurik.kanalsatz_ab/1 aufnehmen oder mit nächstem Bump als Pflichtfeld?

## Methodik

READ-ONLY, jede Aussage mit Datei:Zeile, keine Laufzeitwerte erfunden (statisches Audit; Paritäts-/Speed-Verdicts stammen aus gpu_model_registry.json/onnx_gpu_compat_scan.py). Der 180-min-Stall-Fallback liegt außerhalb des Repos in der externen Kette (/tmp/aurik_kette_20261222.sh; im Repo nur der 24-h-Versuchstimeout sweep_resume_watchdog.py:56 und der --geraet-Schalter).
