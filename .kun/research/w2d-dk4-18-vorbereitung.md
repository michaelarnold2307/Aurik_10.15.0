# D-K4-18-Vorbereitung — Bewertung der 25 Infrastruktur-Module `backend/core/phase_*.py`

**Stand:** HEAD 4676ddae (Persistenz durch den Manager nach read-only-Security-Audit), Inventur 2026-12-12.
Reine Analyse, keine Code-Änderungen, keine Messungen, keine Register-/Paritäts-Änderungen.

## 1. P4-Empfehlung (Kurzfassung — Entscheidung bleibt beim User)

**Empfohlen: Option A — Gate-Erweiterung (P5 nach D-K4-12-Muster) + 4 eigene Register-Zeilen
(D-K4-19…22) jetzt + Träger-Zeile D-K4-18 für die restlichen 21 Module.**

Begründung:

1. Die Träger-Zeile existiert bereits — D-K4-18 nennt alle 25 Modulnamen wörtlich
   (`.github/SOTA_DEFICIT_REGISTER.md:455`). Option B („nur Träger-Zeile") ist damit faktisch
   erfüllt, schließt aber die Lücke „neue Infra-Module können unbemerkt ungebucht bleiben" nicht.
2. Die Inventur hat 3 unverdrahtete Module mit Klang-/Sicherheitsbezug sichtbar gemacht
   (`phase_output_guard` — normativ getestet, kein Produktions-Importeur; `phase_parallelizer` —
   kein Importeur, 8/12 Gruppen-IDs veraltet, §0a-verbotene Phase in der `vocal`-Gruppe;
   `phase_fingerprint` — kein Importeur).
3. Aufwand minimal, kein klangwirksamer Eingriff: zweite Enumerations-Wurzel in
   `validate_phase_coverage` (`scripts/sota_deficit_gate.py:358-383`) + 4 Register-Zeilen.
4. 11 der 25 Module sind reine Utility-Module ohne Klang-/Sicherheitsbezug — eigene Zeilen für
   alle 25 wären unverhältnismäßig (Option C verworfen).

## 2. Methodik und Grenzen

- Datei-Köpfe: jeweils erste 55–120 Zeilen gelesen; bei den 4 priorisierten Modulen die
  vollständigen Entscheidungs-/Guard-Pfade.
- Import-Beziehungen: repo-weiter Grep über `**/*.py` (vollständige Ergebnismenge).
  `scripts/repo_graph.py` nicht ausführbar (kein Terminal-Tool im Turn); `.github/repo_graph.json`
  fehlt im Worktree (geprüft) — Analyse statisch per Grep, jeder Importeur mit `Pfad:Zeile` belegt.
- „Klangrelevant" = wirkt auf das Audiosignal oder auf Pipeline-Entscheidungen
  (Skip/Stärke/Reihenfolge/Rollback). „Sicherheitsrelevant" = Stabilitäts-/Integritäts-Guard
  (NaN/Inf-Schutz, Timeout, Shape-Verträge, Never-worsen, Thread-Safety, Loop-Begrenzung)
  gemäß §0a/§3.9-Verträgen.
- „Kein Importeur" heißt: kein statischer Import in irgendeiner `*.py`-Datei außerhalb des Moduls
  selbst (bzw. außerhalb von Tests); dynamische `importlib`-Pfade über String-Greps mitgeprüft.

## 3. Bewertungs-Tabelle (alle 25 Module)

Legende Buchungsform: **EZ** = eigene Register-Zeile empfohlen · **TZ** = Träger-Zeile (D-K4-18) ausreichend.

| # | Modul | Importiert von | Klang-/Sicherheitsrelevant? | Buchungsform |
|---|---|---|---|---|
| 1 | `phase_steering_guard` | `unified_restorer_v3.py:2084` (default-aktiver Hook), `naturalness_optimizer.py:120`, `studio2026_chain.py:66` | **Ja, beides** (Skip/RETRY/ROLLBACK/STOP, Best-State) | **EZ** (D-K4-19) |
| 2 | `phase_output_guard` | **Kein Produktions-Importeur** — nur `tests/normative/test_stability_invariants.py` | **Ja, Sicherheit** (NaN/Inf-/Hang-Schutz) — unverdrahtet | **EZ** (D-K4-20) |
| 3 | `phase_parallelizer` | **Kein Importeur** (Opt-in) | **Potentiell Klang/Stabilität** (Threads, Blend-Kaskade); IDs veraltet | **EZ** (D-K4-21) |
| 4 | `phase_impact_predictor` | `minimally_invasive.py:29`, `smart_profile.py:62`; indirekt `phase_confidence.py:27` | **Ja, Klang** (Stärke-/Skip-Empfehlungen, Wirkung unbelegt) | **EZ** (D-K4-22) |
| 5 | `phase_aligned_overlap_add` | `adaptive_chunk_processor.py:370` | **Ja, Klang** (Phasenkontinuität an Chunk-Nähten) | EZ (Stufe 2) |
| 6 | `phase_conductor` | `unified_restorer_v3.py:39402` | **Ja, Klang/Steuerung** | EZ (Stufe 2) |
| 7 | `phase_contract_guard` | `unified_restorer_v3.py:67`, `per_phase_musical_goals_gate.py:75` | **Ja, Sicherheit** (Shape-/Layout-Verträge) | EZ (Stufe 2) |
| 8 | `phase_dag` | `unified_restorer_v3.py:12953/12956/14220/14229` | **Ja, Sicherheit/Ordnung** (HARD_BEFORE) | EZ (Stufe 2) |
| 9 | `phase_defect_verifier` | `unified_restorer_v3.py:14920/39421/44397`, `cassette_defect_verifier.py:128` | **Ja, beides** (Never-worsen-Rollback) | EZ (Stufe 2) |
| 10 | `phase_skipping` | `unified_restorer_v3.py:73` (Top-Level!) | **Ja, Klang** (Skip-Entscheidungen) | EZ (Stufe 2) |
| 11 | `phase_ontology` | `artifact_freedom_gate.py:21`, `cumulative_interaction_guard.py:28`, `per_phase_musical_goals_gate.py:1672/4502`, UV3 | **Ja, Sicherheit/Entscheidung** | EZ (Stufe 2) |
| 12 | `phase_strength_contract` | 12 Phasen-Module (`phase_10_compression.py:50`, `phase_11_limiting.py:63`, …) | **Ja, Klang/Sicherheit** (zentrale Stärke-Dosierung) | EZ (Stufe 2) |
| 13 | `phase_impact_recorder` | `unified_restorer_v3.py:43823`, `phase_impact_predictor.py:146`, `self_calibrating.py:29`, `smart_profile.py:63` | **Ja, Datenbasis klangrelevanter Entscheidungen** | EZ (Stufe 2) |
| 14 | `phase_intelligence` | `denker/phase_interaction_denker.py:816` | **Ja, Klang** (Reihenfolge-Empfehlungen) | EZ (Stufe 2) |
| 15 | `phase_display_formatter` | `backend/api/bridge.py:2155/2354`, `bridge_pipeline.py:458` | Nein (Anzeige) | TZ |
| 16 | `phase_error_registry` | `per_phase_musical_goals_gate.py:5476` | Nein (Fehler-Taxonomie) | TZ |
| 17 | `phase_event_bus` | `unified_restorer_v3.py:15826/16005` | Nein (Kommunikationskanal) | TZ |
| 18 | `phase_fazit` | `phases/phase_interface.py:242`, `unified_restorer_v3.py:24656` | Nein (Logging/Anzeige) | TZ |
| 19 | `phase_icons` | `unified_restorer_v3.py:8378`, `phase_names.py:27/41` | Nein (Icon-/Namen-Registry) | TZ |
| 20 | `phase_names` | `unified_restorer_v3.py:38789` | Nein (Namen-Mapping) | TZ |
| 21 | `phase_performance` | `unified_restorer_v3.py:38890` | Nein (Timing-Telemetrie) | TZ |
| 22 | `phase_progress_narrator` | `unified_restorer_v3.py:8324`, `backend/api/bridge.py:2117` | Nein (UI-Text) | TZ |
| 23 | `phase_confidence` | **Kein Importeur** (konsumiert selbst `phase_impact_predictor.py:27`) | Nein derzeit (unverdrahtet) | TZ |
| 24 | `phase_fingerprint` | **Kein Importeur** | Nein derzeit (unverdrahtet) | TZ |
| 25 | `phase_interference` | **Kein Importeur** | Nein derzeit (unverdrahtet) | TZ |

## 4. Exakte Vorschlagszeilen (K4-Format, 8 Spalten — nur nach User-P4-Entscheidung buchen)

Die vier vollständigen Vorschlagszeilen D-K4-19…22 (mit Belegen und Folgeschritten) liegen im
Security-Audit-Bericht der Worker-Runde (turn_0da99131a7394f65a48862d5554727c5) vor; Kerninhalte:

- **D-K4-19 `phase_steering_guard`:** klangwirksam + stabilitätsrelevant, default-aktiv via
  Instance-Level-Hook (`unified_restorer_v3.py:2084–2099`); Entscheidungs-Schwellen +0,02/−0,05/−0,10
  HPE-Delta (`phase_steering_guard.py:139–234`); Doktrift vermerkt: Docstring nennt
  „PMGG>0,92 und HPE>0,72" (`:7–8`), Code prüft HPE>0,68 + Phasen-Index ≥12 (`:150–160`).
  Folgeschritt: Wirkungs-/Never-worsen-Beleg auf Referenz-Songs vor Status-Flip.
- **D-K4-20 `phase_output_guard`:** sicherheitsrelevant (Spec 08 §3.9.1/§3.9.3,
  `.github/specs/08_architecture_and_distribution.md:374–392`); **kein Produktions-Importeur** —
  Verdrahtungs-Nachweis ODER dokumentierte äquivalente Absicherung je Phase offen.
- **D-K4-21 `phase_parallelizer`:** Opt-in ohne Importeur; Gruppen-IDs veraltet
  (`phase_01_forensics` vs. Ist `phase_01_click_removal`, `phase_35_multiband_compression` vs.
  §0a-verboten, …); `vocal`-Gruppe führt `phase_42_vocal_enhancement` (VERBOTEN im
  Restoration-Modus, §0a (copilot-instructions.md)); Kommentar „max-magnitude blend" (`:124`)
  weicht vom 50/50-Blend (`:128–133`) ab.
- **D-K4-22 `phase_impact_predictor`:** klangrelevant; Produktions-Importeure
  `minimally_invasive.py:29`, `smart_profile.py:62`; Konsumenten-Wirkung unbelegt.

## 5. Sicherheits-/Risiko-Beobachtungen (Low/Info)

- `phase_steering_guard.py:230–241`: `phase_history` wächst unbegrenzt (kein Cap),
  `record_phase` kopiert je Update das volle Audio (`best_audio = audio.copy()`) — Speicherwachstum. Low.
- `phase_parallelizer.py:88–118`: `ThreadPoolExecutor` teilt das mutable `context`-Dict über
  Gruppen-Threads — Datenrace-Potenzial; latent (unverdrahtet). Low.
- `phase_output_guard.py:102–110`: `exc.shutdown(wait=False)` lässt einen hängenden
  Inference-Thread bewusst weiterlaufen — dokumentiertes Design, Rest-Risiko. Low.
- Positiv: In allen 25 Modulen keine Netzwerk-/Upload-Funktionen, keine Secret-Verarbeitung;
  Guard-Kette (contract_guard → ontology → defect_verifier → steering_guard) mehrfach verdrahtet
  und mit `logging.getLogger(__name__)`-Konvention (§III) umgesetzt.

## 6. Nicht verifiziert / offen

- `scripts/repo_graph.py` wurde nicht ausgeführt; Import-Analyse statisch per Grep.
- Keine Messungen (Vorgabe) — alle Wirkungsaussagen als unbelegt gekennzeichnet.
- **P4-Scope-Entscheidung bleibt beim User** (Option A/B/C; Empfehlung A).
