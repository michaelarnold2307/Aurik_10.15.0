# SOTA-Inventur: Produktreife-Infrastruktur (Gates, CI, Tests, Releases) — Aurik 10

**Erhebungszeitpunkt:** 2026-12-12 · **Modus:** strikt read-only (keine Änderungen, keine Pipeline-/Test-Läufe, keine Messungen, keine CPU-/GPU-Last — Mess-Watchdog nicht gestört). Alle Aussagen sind Quellen-Lesungen; nichts wurde ausgeführt.
**Quellenbasis:** `.pre-commit-config.yaml`, `.github/workflows/*.yml` (4 Dateien), `docs/TODOS_SOTA_ROADMAP.md` (3563 Zeilen, vollständig gelesen), `docs/SOTA_HANDOVER.md` (Auszüge), `.github/SOTA_DEFICIT_REGISTER.md` (Auszüge), Skript-Köpfe, `CHANGELOG.md`, `README.md`, `pyproject.toml`, `backend/core/version.py`, UAT-/Audit-JSONs, Norm-Vorschlags-Reports.

---

## 1. Gate-Katalog

### 1.1 Pre-Commit-Hooks (`.pre-commit-config.yaml`, 83 Hook-Einträge)

Alle Hooks blocken per Definition den Commit bei Exit ≠ 0. „fail-closed“ ist dort markiert, wo die Dokumentation (AGENTS.md §2, N2-Bericht 2026-12-04, Register) das Verhalten explizit zusichert (Blockade auch bei unbekanntem/unerwartetem Zustand statt Durchlass).

**A) Standard-Hygiene-Hooks (17, `pre-commit-hooks`-Repo):**

| Hook | Zweck |
| --- | --- |
| trailing-whitespace / end-of-file-fixer / mixed-line-ending / fix-byte-order-marker | Whitespace-/Zeilenende-Hygiene |
| check-yaml / check-toml / check-json / check-ast | Syntax-Validierung der jeweiligen Formate |
| check-merge-conflict | Merge-Konflikt-Marker verhindern |
| check-case-conflict | Case-Sensitive-FS-Dateikonflikte |
| check-docstring-first | Docstring muss vor Code stehen |
| check-executables-have-shebangs / check-shebang-scripts-are-executable | Shebang-/Executable-Konsistenz |
| check-added-large-files | große Dateien blockieren |
| debug-statements | `breakpoint()`-Reste blockieren |
| detect-private-key | private Schlüssel erkennen |
| no-commit-to-branch | direkte Commits auf geschützte Branches verhindern |

**B) Tool-Hooks (9):** ruff (Lint), ruff-format (Format), pyupgrade, flake8, mypy, bandit (Security-Lint), markdownlint, yamllint, prettier.

**C) Projekt-Hooks (57):**

| Hook | Zweck | fail-closed / Besonderheit |
| --- | --- | --- |
| snyk-guard | Snyk-Security-Scan | benötigt `SNYK_TOKEN`; ohne Token SKIP → **derzeit nur begründet übersprungen** (Handover) |
| aurik-surgical-check | Änderungsminimalismus (chirurgischer Eingriff) | |
| aurik-denker-intelligence | Denker-Schicht-Intelligenz-Vertrag | |
| no-production-stubs | keine Produktions-Stubs | |
| musical-goals-thresholds | Musical-Goals-Schwellen | |
| aurik-compliance | R01–R20-Compliance-Regeln (hardkodiert) | |
| aurik-ruff-critical-static-gate | nur kritische Ruff-Regeln (F821/F601/B009/I001) | |
| aurik-verboten-linter | VERBOTEN.md-Regeln V01–V52 | **fail-closed** |
| aurik-bug-prevention | Anti-Pattern-Scan (`scan_anti_patterns.py`) | |
| aurik-code-weakness | statischer Schwachstellen-Scan | `--fail-on critical` |
| aurik-spec-integration | vollständige Vorgaben-/Spec-Integration (GEBOTE/VERBOTEN-Matrix, Spec-Index, normative Kette) | `--fail-on error` |
| aurik-gate-contract-tests | Vertragstests der Gates selbst | |
| aurik-horordnung-calibration | psychoakustische Invarianten (Hörordnung §8a) | |
| aurik-crossfire-guard / aurik-stash-drift-guard | Konflikt-/Stash-Drift-Schutz bei paralleler Arbeit | |
| aurik-type-ignore-order | `type: ignore`-Reihenfolge-Konvention | |
| aurik-mypy-real-bug-gate | mypy-Real-Bug-Gate | fail-closed (N2-Liste) |
| aurik-format-string-guard | Format-String-Sicherheit | |
| aurik-contract-validator | Vertrags-Validierung | |
| aurik-import-breaking / aurik-import-shadow-guard | Import-Bruch-/Shadowing-Schutz | |
| aurik-anti-regression | Regressions-Schutz | |
| aurik-drt-vertrag | DRT-Vertrag (Defekt-Reparatur-Trainingsvertrag) | |
| aurik-wettbewerbs-paritaet | Wettbewerbs-Paritäts-Gate (RX-12) | Pinned Gate |
| aurik-g188-wirkungskalibrierung | §G188-Wirkungskalibrierung | |
| aurik-sys-executable-guard / aurik-static-value-guard / aurik-calibration-guard | sys.executable-/Konstanten-/Kalibrierwert-Schutz | |
| aurik-language-guard / aurik-perceptual-guard | Sprach-/Perzeptiv-Guards | |
| aurik-closed-loop-guard / aurik-reproducibility-guard / aurik-sota-guard / aurik-blindtest-metrics | Regelkreis-/Reproduzierbarkeits-/SOTA-/Blindtest-Guards | |
| aurik-unit-smoke | Unit-Smoke (`tests/unit`, maxfail=3) | |
| aurik-flag-wirkung-gate | jeder `use_*`-Schalter braucht Lesestelle/Register-Zeile | fail-closed (D-K3-92) |
| aurik-coverage-gate | RELEASE_MUST-Testabdeckung | |
| aurik-id-registry | ID-Zitierdisziplin (R1 unbekannte IDs, R2 nackte Zitate) | **fail-closed** |
| aurik-defect-coverage / aurik-genre-single-source / aurik-ear-parity | Defekttyp-/Genre-/EAR-Konsistenz | |
| gebote-verifier | GEBOTE-Katalog-Teilmenge | |
| aurik-file-lifecycle | Write-Gate: neue Datei ⇒ FILE_REGISTRY-Eintrag | **fail-closed** |
| aurik-doc-consistency | tote Links/Doku-Zahlen (N12-Hintergrund) | |
| aurik-version-guard | Version `backend/core/version.py` ↔ `Aurik10/__init__.py` | |
| aurik-version-consistency | pyproject/README/CHANGELOG ≡ version.py (Single Source of Truth) | |
| aurik-utf8-hygiene / aurik-symbol-duplicates / aurik-repo-graph-check | Encoding-/Symbol-/Repo-Graph-Konsistenz | |
| aurik-model-wiring | Modell-Verdrahtungs-Pins | |
| aurik-sota-deficit-gate | SOTA-Defizit-Register (Statuswechsel-/Domänen-Evidenz) | **fail-closed** |
| aurik-zielformel-check | Zielformel-Verdrahtung | |
| aurik-wohlklang-system-gate | Ordnungs-Sweep-Beleg (versionsgebunden, D-K3-159) | blockt ohne gültigen Beleg |
| aurik-wohlklang-gate | Wohlklang-Gate | |
| aurik-layout-invariant | Stereo-Layout-Invariante (C,N) | |
| conventional-commit-msg | Conventional Commits | |
| aurik-abnahme-tier | Abnahme-Tier-Deklaration im Commit (N7-Hintergrund) | |

`default_stages: [pre-commit]` begrenzt die Hooks auf den Commit-Pfad (kein Doppel-Lauf in commit-msg/pre-push). Bekannte Schwäche (N2-Bericht): mehrere fail-closed Hooks (Weakness-Scan, VERBOTEN-Linter, sota-deficit, ID-/File-Registry, doc-consistency, mypy-Real-Bug) liefen lange in **keinem** CI-Workflow und sind datei-getriggert.

### 1.2 CI-Workflows (4 Dateien)

| Workflow | Trigger | Zweck / Jobs |
| --- | --- | --- |
| **ci-lite.yml** („Aurik CI Lite“) | `push` auf `main`, `clean/**`, `dev/**`; `pull_request` auf `main` | Schnelle CI-Teilmenge. Jobs: `pr-evidence-gate` (Spec-/Code-Änderungen brauchen PR-Evidenzblock), `snyk-guard` (Security-Scan, `secrets.SNYK_TOKEN`), `determinism-gate` (normativ), `export-guard` (Audio & Metadaten), `normative-guard` (No Production Stubs), `gui-smoke-gate` (offscreen), `evaluation-gate` (§v10.995 das EINE Evaluations-System), `scope-lint-gate` (§v10 A2), `type-gate` (mypy), `lint-gate` (ruff), `coverage-gate` (RELEASE_MUST, normativ) |
| **nightly-quality.yml** („Aurik Nightly Quality“) | `schedule` cron `0 2 * * *` + `workflow_dispatch` | Ein Job `nightly-quality`: Nightly Spec-Evidence-Gate (24 h), RELEASE_MUST-Coverage-Report, Spec-Drift-Check, VERBOTEN-Compliance-Check, normative Export/Fallback/Sample-Rate-Gates, AMRB-CI-Gate, Report-Upload |
| **solo-release-gate.yml** („Aurik Solo Release Gate“) | `push` auf `main` + `workflow_dispatch` | Jobs: `solo-spec-evidence-gate` (erzwingt Evidenz-Artefakt für Spec-Änderungen) + `normative-guard` (Compliance- und Drift-Checks, normative Tests, Report-Upload) |
| **ci-cross-platform.yml** („Aurik CI Cross-Platform“) | `push` + `workflow_dispatch` | Jobs: `platform-compat` (Python 3.10.12) und `test-cross-platform` (Matrix `ubuntu-22.04`/`windows-2022` × Python-Versionen; GPU-Capability-Detection, ErrorGuard-Coverage-Audit, Cross-Platform-Tests, Quick Smoke, Log-Upload bei Fehlschlag) |

---

## 2. Versionsstand

**Ist 10.15.0 korrekt? Ja — konsistent in allen vier geprüften Quellen:**

| Quelle | Wert | Beleg |
| --- | --- | --- |
| `backend/core/version.py` (Single Source of Truth, seit 2026-10-05) | `10.15.0` | Datei-Head |
| `pyproject.toml` | `version = "10.15.0"` | Zeile 11 |
| `README.md` | `**Version:** 10.15.0 · Stand 2026-12-11` | Zeile 3 |
| `CHANGELOG.md` | Head-Eintrag `10.15.0 (2026-12-11)` | Zeile 1 |

Erzwungen durch die Hooks `aurik-version-guard` (version.py ↔ Aurik10/`__init__.py`) und `aurik-version-consistency` (`scripts/check_version_consistency.py`: pyproject/README/CHANGELOG ≡ version.py; historischer Anlass: zwei Patch-Stände Drift).

**D-K3-159 — was vor Freigabe verlangt wird (neu: Sweep unter 10.15.0):**
- Register-Zeile D-K3-159 (K3, **Status „geschlossen“** für die Gegenmaßnahme): `scripts/wohlklang_system_gate.py` (Z. 239) bindet den 10-Titel-Wohlklang-Sweep-Beleg **hart an `AURIK_VERSION`** — ein Versions-Bump invalidiert die gesamte Sweep-Evidenz und blockt jeden Commit, bis ein **kompletter Neu-Sweep unter der neuen Version** gemessen ist. Geschlossen wurde 2026-12-08 nur die Fehlermeldung (benennt jetzt Ursache + Gegenmaßnahme „VERSION GEÄNDERT … Neu-Sweep unter der neuen Version einplanen“, Pin `test_versions_kopplung_fehler_meldung_pin`). Das **Verfahren selbst bleibt**: kein Bump ohne eingeplanten Neu-Sweep; Commit-Splitting ohne Versionsänderung.
- `docs/SOTA_HANDOVER.md` Z. 584: „Der aktuelle Entwicklungsstand ist 10.15.0; **vor Freigabe ist wegen der Versionsbindung der 10-Titel-Wohlklang-Evidenz ein vollständiger Neu-Sweep unter 10.15.0 einzuplanen und zu bestehen (D-K3-159)**.“
- Aktueller Sweep-Status (Handover, Stand 2026-12-06/07): Systemnachweis-Sweep läuft auf GPU (Versuch 3, `AURIK_FORCE_CPU=0`, venv_rocm72); Versuch 1 (CPU, ~18,5 h) und 2 (11,3 h, versteckter CPU-Zwang durch `setdefault("AURIK_FORCE_CPU","1")`) ohne Beleg abgebrochen. Bis `SWEEP_GPU2_EXIT=0` + `wohlklang_system_gate.py` grün bleibt der Beleg-Commit offen (bisher nur begründet übersprungen, Commit `09252fd2`).

---

## 3. Lücken für „maximale Produktreife“

### 3.1 TODOS_SOTA_ROADMAP.md — Status je Eintrag (Stand der Datei, 3563 Zeilen)

**Arbeitspakete WP-0…WP-8 (Neufassung 2026-10-06):**
| WP | Status |
| --- | --- |
| WP-0 SOTA-Defizit-Register + Gate | ✅ erledigt (Register 20 Einträge K0=9/K1=2/K2=5/K3=4, Gate fail-closed im Pre-Commit) |
| WP-1 §III.11-Lücken-Audit (Richter + Signalpfad K2) | überwiegend erfüllt; Scope erweitert (K2-Signalpfad-Vocoder); teils offen |
| WP-2 Phantom-ML/Phantom-Referenzen | offen (konkretisiert: 17 TorchScript-Stubs + 1 No-Op + 2 K3-Referenzen) |
| WP-3 Wohlklang-Ordnung-Forensik | offen; neue Vocoder-Hypothese |
| WP-4 GPU-Finetunes F3/F4/F8…F12 | F4 abgeschlossen; F3 auf P1 (Rollout offen: Test-Suite + Budget + §4); F8/F9/F5 GPU |
| WP-5 SGMSE+ A/B + HR-V1-Budget | teilweise belegt (HR-V1-A/B liegt vor); SGMSE-A/B + Budget offen |
| WP-6 WF-V4, TP-V2, BEATs-Head | BEATs geschlossen; WF-V4/TP-V2 extern blockiert (Checkpoints) |
| WP-7 F13/F14 Label-Korpora | blockiert (Daten: Gender-/Genre-Labels, echte Träger) |
| WP-8 MUSHRA-Studie n≥30 | extern blockiert (menschliche Hörer) |

**SOTA-Maßnahmen SOTA-M1…M23 (Welle A–E):**
- **M1** (Hörproben-Runde KP-1): entschieden 2026-10-30 (K0-Runde, u. a. D-K0-2 NO-GO). **M2** (§9-Sign-offs, 8 Zeilen): teilweise (EAR-VAE v1↔v2 entschieden; 7 Zeilen offen — Maintainer). **M3** (MUSHRA-Entscheidung B2): offen — Nutzerentscheidung. **M4** (hängende Abnahmen T6-1, SGMSE, B1/B3/B4): offen.
- **M5** (Musik-VAD Silero→PANNs): teilweise. **M6** (BigVGAN-F3 als Studio-Finisher): vorbereitet, W-1 gesperrt. **M10** (Musik-MOS-Orakel): Teil abgeschlossen, Veto nach Kalibrierung offen. **M11** (Vokal-Identität/SingMOS): teilweise (KP-3 done, D-K4-6 offen).
- **M7** (BW-v5-Re-Training): Gate bestanden 2026-10-27; Hör-Sign-off offen (+17 dB HF-Boost). **M8** (A-SPADE-Declipper-Challenger): in-arbeit — Never-worsen verfehlt (CPU-Holdout: nur 22/48 Titel positiv, 5 Rückschritte), kein Rollout; weitere Explorations-/Gegenproben dokumentiert, kein Flag-Flip. **M9** (TF-GridNet-Denoiser): in-arbeit — Training fertig (30/30), Never-worsen-Gate + Hörabnahme offen. **M12** (WF-V4/TP-V2): B3 abgelehnt (1/6 bzw. 0/6 Vorteile), Flags AUS. **M13** (C-Ganzsong + Per-Stem-Standard): offen. **M14** (Cantus): in-arbeit — pretrain+fine_tune fertig (30/30, D-K3-88 GPU-Nachweis), domain_adapt-Daten vorhanden; Aktivierung §4. **M15** (RT60-Regressor): in-arbeit, Daten offen. **M16** (BANQUET Real-Vinyl-Finetune F12): offen (Daten D1 + Lizenz §9/7). **M17** (Symphonia/GaCELA): in-arbeit (Hygiene erledigt; Full-Training offen).
- **M18** (Daten D1–D6): Leerrillen-Noise-Bank ✓ (2026-11-17); Paare/Echt-Träger/Labels/MUSHRA offen.
- **M19** (Phantom-ML): abgeschlossen (D-K3-3). **M20** (§III.11-Audit): teilweise. **M21** (Ordnungs-Forensik): abgeschlossen (36 Verstöße; Gegenmaßnahme = M6). **M22** (K3-Restbestand): teilweise (D-K3-54/37/40 geschlossen; D-K3-38 in-arbeit; D-K3-23/31/62/64/65 + D-K3-21 offen). **M23** (Doku-Konsistenz): geschlossen.

**Roadmap-Abschluss-Matrix (Kern-Einträge):**
- TODO-P0-1 (53×→32×-Laufzeit): Teil-erledigt (Messung + Attributions-Korrekturen, Analyse-Cache, P6/P7); Rest **GPU-gebunden**. TODO-P0-2/P0-3, TODO-P1-1, P1-3, P1-5…P1-12: geschlossen. TODO-P1-2 (VS-1/GSEP): Teil-aufgeklärt — extern blockiert (Gewichte). TODO-P1-4 (Blind-Hörstudie): extern blockiert. P1-7/P1-10: umgesetzt + verifiziert (2026-11-03).
- Q1 HR-V1: nach Budget-Befunden aktiv mit Längen-Deckel (1,04× RT), Hörstichprobe C4 offen. Q2 FlashSR-F4: unblocked, Finetune-Gate D-K3-94 **verfehlt** (−4,61 dB ΔSDR). Q3 Separation-SOTA / Q4 WF-V4: extern blockiert. Q5 Blind-Hörstudie: extern. Q6 CIPIC-HRIR: Ausbaustufe. P1 GPU-Ports: GPU-gebunden. P2 Phase-Gap-Rest: offen. P3 PLM-Residency: offen. P5 Demucs-Budget: offen.
- R1/R4/R5/R7/R8, PSY-A1/A2/A3/A4/A5/A7/A8, R2 (MuQ-MOS), R3 teilweise (GPU), R6 (GPU): überwiegend geschlossen; R3/R6 GPU-gebunden.
- SUP-F1…F8: alle behoben/belegt (SUP-F4-Rest GPU-gebunden).
- ANA-1…ANA-11 (SOTA-Analogie-Sweep): alle umgesetzt (2026-09-17).
- §PERF-R1…R20: umgesetzt mit Messungen; verbleibende Hebel (GPU-Ports der Kaskaden-Messkette, Phase-Gap-Rest) offen.
- Defizit-Sweeps 1+2: geschlossen — Vollsuite 16 948 passed / 0 failed (2026-09-16) belegt.

**Register-Stand (maschinell geparst 2026-12-07):** 183 Zeilen, **21 offen** — offene Klassen: K4 (SOTA-Definition je Pfad), hör-/GPU-/modellgebundene Zeilen (D-K3-65/87/94/95/96/97, D-K4-*), menschliche Abnahmen.

### 3.2 Offene Release-Gates / bekannte Rot-Zustände

1. **Wohlklang-System-Gate (D-K3-159):** Beleg ist versionsgebunden; Neu-Sweep unter **10.15.0** läuft (GPU-Versuch 3). Bis zum grünen Gate bleibt der Beleg-Commit offen (nur begründet übersprungen).
2. **Snyk:** Pre-Commit-`snyk-guard` + CI-Job `snyk-guard` ohne `SNYK_TOKEN` → übersprungen; Security-Scan aktuell nicht enforced (menschlicher Schritt).
3. **UAT-Frische/NO-GO:** aktuellster UAT-Lauf `audit/uat_results_2026-11-23.json` (v10.14.0): 14/15 Restoration, 15/15 Studio, 6/7 Gates, `pytest_exit_code 1`, **NO-GO**, Regression `NOT_EVALUATED`; `audit/daily_real_audio_gate_status.json` Status **„attention“**. Der Normativ-Test `test_real_audio_restoration_quality_gate.py` stand am 2026-11-15 auf 9 passed/1 skipped (UAT-Frische D-K3-13); mit dem 11-23-NO-GO-Artefakt ist die Frische-Frage erneut offen (nicht ausgeführt — Verbot).
4. **Roter Test dokumentiert:** `test_grad_accum_entspricht_grossem_batch` (TF-GridNet-Akkumulation) ist in der `.venv_aurik`-Umgebung **rot** (`FileNotFoundError`; D-K3-88/Handover Z. 1735) — kein Cantus-Beleg.
5. **Lastabhängiger Test:** `test_muq_mulan_plugin.py::test_onnx_embedding_deterministic_and_shape` fällt unter Swap-Druck aus (D-K3-136, §G5-Beleg statt Regress).
6. **Compliance-Altlast:** `aurik-compliance` meldete auf `main` 9 R21-Verstöße (D-K3-129, `backend/aurik_models/`; Stand 2026-12-04).
7. **CI-Paritätslücke (N2):** HEAD war am 2026-12-03 rot (mypy 2 Fehler, ID-Registry R2), weil zentrale fail-closed Hooks nicht in CI liefen — Befund behoben, die strukturelle Lücke (Hooks ⊆ Workflows) ist als Normvorschlag N2 gebucht.
8. **Menschliche Sign-offs (nicht autonom):** §4-Hör-Sign-offs (13 Witness-Kanäle in 3 Sitzungen, Declip-Runbook, W-1, BW-V5, material_crnn, N4-Swap), D-K4-11-Hör-Sitzung (63 balancierte Paare), Ganzsong-/Chunked-Parität D-K3-150 (nach dem Sweep), Cantus/Symphonia-Aktivierung (§4).

### 3.3 Abhängigkeiten: GitHub-Secrets und menschliche Freigaben

- **GitHub-Secret:** einziges referenziertes Secret in den Workflows ist **`SNYK_TOKEN`** (ci-lite.yml, Job `snyk-guard`) — laut Handover **fehlt** und ist ein menschlicher Schritt. Sonst nur implizites `GITHUB_TOKEN` (Artefakt-Uploads).
- **Menschlich/Maintainer:** N1–N12-Freigabe; Spec-/copilot-instructions-Änderungen (Evidenzbericht + PR-Evidenzblock + Sign-off); §4-Hör-Instanz (alle Flag-Flips); Hörer-Panel (MUSHRA n≥30, Witness-Kanäle); Nutzerentscheidungen (M3, D-K3-21-Nutzer-A/B).
- **Extern blockiert:** VS-1/GSEP + Demucs-v5 (Gewichte/Lizenzen), WF-V4/TP-V2-Checkpoints, Trainingsdaten (Gender-/Genre-Labels, Echt-Träger ≥50 je Klasse, Vinyl↔Reissue-Paare ≥30).

### 3.4 Norm-Vorschläge N1–N12 — Dokumentation und Entscheidungsweg

- **Dokumentiert in:** `docs/reports/current/2026-12-04_sota_pfad_inventur_runde2.md` §6 (Tabelle N1–N12 mit Prio, Beleg, Wortlaut-Kern, Durchsetzung); Umsetzungsstand: `docs/reports/current/2026-12-07_sota_gesamtpfade_inventur.md` §3 („strikt 1:1, N-Programm KOMPLETT bis auf 8 gebuchte Drift-Paare“ — d. h. die Lücken sind als Register-Zeilen gebucht, **nicht** als Normen umgesetzt); Maintainer-Empfehlungen je Vorschlag: `docs/guides/MENSCHLICHE_PFADE_20261207.md` Gruppe D („N5/R22-N6 teilweise umgesetzt“); SNYK-Schritt in derselben Datei.
- **Wer entscheidet:** **Maintainer** (Handover Z. 348/363: „N1–N12-Normvorschläge — Maintainer-Freigabe“; Änderungen an `copilot-instructions.md`/Specs brauchen Evidenzbericht, ausgefüllten PR-Evidenzblock und Maintainer-Sign-off; Regeländerung ⇒ hartkodierte Skripte nachziehen: `compliance_check.py`, `aurik_verboten_linter.py`, `gebote_verifier.py`).
- **Kurzinhalt:** N1 kanonische Produktionswurzeln + Gate-Abdeckung (P1) · N2 CI-Parität „main bleibt grün“ (P1) · N3 §V5-Dither-Präzisierung (P1) · N4 Dither messbar abnehmen (P1) · N5 §V6-Pegel-Klassen (P1, teilweise R22) · N6 §G5-Last-Unabhängigkeit härten (P1, teilweise R22) · N7 §G15-Abnahme-Tiers (P2) · N8 Build-Identität in Belegen (P2) · N9 Parallelbetrieb in AGENTS.md (P2) · N10 `type: ignore`-Politik (P2) · N11 Alle-Pfade-Pflicht auf die Bridge (P2) · N12 Dokumentzahlen maschinell + Test-Güte-Ratchet (P3).

---

## 4. Test-Landschaft

### 4.1 Anzahl (nur gezählt, nichts ausgeführt)

| Verzeichnis | `ls … | wc -l`-Äquivalent | Methode / Hinweis |
| --- | --- | --- |
| `tests/unit` | **944 Einträge** = 943 Dateien + 1 Unterverzeichnis (`test_denker/` mit 10 Dateien) | Gezählt über `git ls-files` in Buchstaben-Präfixen (a–m: 422, n–r: 312, s–z: 215 = 949 `test_*.py`-Dateien inkl. 10 in `test_denker/`; minus 10 ⇒ 939 Top-Level-Testdateien) + 4 Nicht-Testdateien (`__init__.py`, `conftest.py`, `calibration_context_linter_baseline.txt`, `verboten_linter_baseline.txt`). Arbeitsbaum sauber (keine ungetrackten Dateien unter `tests/unit`). `ls`-Tool selbst kappt bei 500 Einträgen ⇒ Zählung per Git. |
| `tests/normative` | **98 Dateien** (keine Unterverzeichnisse) | Git-Liste vollständig erhalten; identisch mit `ls`-Ergebnis (80 sichtbar + 18 vom LS-Cache ausgelassene). |

Historische Vollsuite-Bezugsgröße (Roadmap, 2026-09-16): **16 948 passed / 0 failed**.

### 4.2 Bekannte rote/flaky Tests (nur aus Handover/Register gelesen — NICHT selbst ausgeführt)

- **Richtigstellung zur Aufgabenannahme:** `tests/unit/test_gpu_kette1_wiring.py` ist laut allen Belegen **grün** (7/7 → 10/10 → 14/14 → 23/23 → 24/24; letzter Stand D-K3-87 „23/23 grün“). **Rot in `.venv_aurik` ist** der generische TF-GridNet-Test `test_grad_accum_entspricht_grossem_batch` (`FileNotFoundError`; D-K3-88-Registerzeile + Handover Z. 1735: „der allgemeine TF-GridNet-Akkumulationstest ist in der `.venv_aurik`-Umgebung rot und kein Cantus-Beleg“).
- `test_muq_mulan_plugin.py::test_onnx_embedding_deterministic_and_shape`: lastabhängig (Swap-Druck → ml_memory_budget blockt ONNX-Session; D-K3-136).
- `tests/normative/test_real_audio_restoration_quality_gate.py`: 2026-11-15 auf **9 passed, 1 skipped** (Skip = UAT-Frische, D-K3-13, nach Harness-Limit-Fix); vorher 8 passed/1 skipped/1 failed.
- `aurik-compliance` auf `main`: 9 R21-Verstöße (D-K3-129; Stand 2026-12-04-Bericht).

### 4.3 UAT-Status (Köpfe gelesen)

- `docs/reports/current/uat_results_latest.json` (**kanonischer Ort**; `audit/uat_results_latest.json` existiert **nicht**): `generated_at 2026-11-11`, `aurik_version 9.10.77`, 15 Restoration-Kriterien mit Status **ERROR** (R1–R5 sichtbar), Summary `restoration_passed 0`, `criteria_executed 15`, **CONDITIONAL** — das ist der D-K3-104-Accounting-Bug (ERROR floss in keinen Zähler), der am 2026-11-15 geschlossen wurde.
- `audit/uat_results_2026-11-15.json` (per Handover): 0 ERROR, **14/15 Restoration PASSED** (R5 echter Stereo-Befund), 15/15 Studio, 5/7 Gates, **GO** (29/30).
- `audit/uat_results_2026-11-23.json` (aktuellster Lauf): `aurik_version 10.14.0`, 14/15 Restoration, 15/15 Studio, **6/7 Gates**, `pytest_exit_code 1`, **NO-GO**, `regression_status NOT_EVALUATED`.
- `audit/daily_real_audio_gate_status.json`: `generated_at 2026-11-23`, **status „attention“**, `latest.date 2026-11-23`, `recommendation NO-GO`, `r5_r12` 7/8 (Passrate 0,875).

---

## 5. Fazit (Produktreife-Befund, kompakt)

**Stark:** 83 Pre-Commit-Hooks inkl. fail-closed Norm-Gates (VERBOTEN, ID-Registry, SOTA-Defizit, File-Lifecycle, Wohlklang-System-Gate), 4 CI-Workflows mit Release-Gates, versionskonsistente 10.15.0-Lage, ~1000 Testdateien, UAT-Kette mit ERROR-Accounting-Fix.
**Offene Reife-Lücken:** (1) Neu-Sweep unter 10.15.0 (D-K3-159) läuft noch — bis dahin Beleg-Gate nur übersprungen; (2) `SNYK_TOKEN` fehlt → Security-Scan nicht enforced; (3) CI-Parität der fail-closed Hooks (N2) strukturell ungelöst; (4) N1–N12 warten auf Maintainer-Freigabe; (5) 21 offene Register-Zeilen + menschliche §4-/Panel-Abnahmen (Witness-Kanäle, MUSHRA, Declip, BW-V5 …); (6) bekannter roter TF-GridNet-Test in `.venv_aurik` + lastabhängiger MuQ-Test; (7) aktuellster UAT-Lauf (2026-11-23) ist **NO-GO** (1 Restoration-Fail, pytest exit 1) — der „GO“-Stand stammt vom 2026-11-15.

**Verifikation dieser Erhebung:** rein lesende Quellen-Lektüre; Testanzahlen aus der Git-Trackliste (Worktree ohne ungetrackte Änderungen in `tests/`); keine Tests, Hooks, Pipelines oder Messungen ausgeführt (hartes Verbot eingehalten).
