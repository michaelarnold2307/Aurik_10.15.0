# Analyse-Bericht Welle B — Acht D-K3-Zeilen (2026-12-16)

> Maschinelle Vorarbeit für die Buchungs-Welle: statische, belegbasierte
> Analyse je Zeile mit fertigem Register-Textvorschlag. Messungen, die eine
> ausführende Sitzung verlangen, sind markiert; „grün“-Angaben aus Register/
> Berichten sind als aufgezeichnet gekennzeichnet. Arbeitssprache Deutsch;
> Zitierdisziplin AGENTS.md §5. Quellen: Register-Zeilen D-K3-97/-150/-170/-175/
> -174/-169/-153/-94 in `.github/SOTA_DEFICIT_REGISTER.md` + die je Zeile
> genannten Belege.

## 1. D-K3-97 — Clipping-Ursache: Ursachen-Kette ABSCHLIESSBAR (Schritte 1–2 belegt)

**Belege (gelesen/verifiziert):** `docs/reports/current/2026-11-11_declip_never_worsen_und_ursachenpruefung.md`,
`backend/core/phases/phase_07_declipper.py`, `backend/core/dsp/wohlklang_zeuge.py:88-90`, Register D-K3-95/97/106.

**Kette (7 Glieder, belegt):**
1. **PCHIP als Ursache: widerlegt** (Messungen 1–4 vom 2026-11-11): auf den D-K3-95-Sättigungs-Proben ΔSDR 0,00 dB; auf echten sparse Hard-Clips −6,84/−17,70/−115,97 dB SDR (Decken 0,90/0,95/0,99).
2. **Declipper nicht im Produktionspfad:** einzige Aufrufstelle `coordinated_repair.py:1361`; 0 Treffer im UV3-Log der 12 Schadens-Paare.
3. **Wahre Ursache der Jets-Verschlechterung (0,478→0,716):** (a) Loudness-Normalisierung `target_rms 0.15` ⇒ Gain 0,2995; (b) **§V8-State-Leck** — Kontext-Test: gleicher Input mit vinyl+kassette vorher ⇒ Hash `50ef5583…` ≠ solo `be0e87cb…`; Gegenbeweis nach Fix: kontextunabhängig wieder `be0e87cb…`.
4. **Schritt 1 Reproduzierbarkeit:** Declipper bit-identisch (2 Läufe, SHA256 gleich, 2026-12-04); Boogie·clipping 3 Läufe Seed 42 ⇒ 3× `be0e87cb…`.
5. **Schritt 2 Pegelkette:** `_histogram_clip_threshold` statisch auf [0,85…0,999] geklemmt; SDR 25–26,5 dB auf Sinus-Testmaterial.
6. **Schritt 3 (Detektor-Untergrenze 0,85):** §4-Hör-Entscheidung — nicht autonom, bleibt §4-Aufgabe (kein Blocker für die Kette selbst).
7. **Schritt 4 (defektlast-Grenzen):** als Zertifikats-Grenzen dokumentiert (`2026-11-11_defektlast_zertifikatsgrenzen.md`) + im Code gepinnt (`wohlklang_zeuge.py:88-90`; Vollfenster ohne Zertifikat in `defekt_delta.py:75-79`). Erweiterung = Metrik-Zertifizierungs-Entscheidung, kein Teil der Ursachen-Kette.

**Register-Textvorschlag (Status → `geschlossen`):** Beleg = vollständige Kette (1)–(5) mit den oben genannten Belegen; NICHT Teil der Kette: Detektor-Untergrenze 0,85 = §4-Hör-Entscheidung (→ D-K4-1-Declip-Paket); defektlast-Grenzen als Zertifikats-Grenzen dokumentiert.

## 2. D-K3-150 — IMD-Sprung: Verhalten dokumentiert, Parität RAM-blockiert

**Belege:** `docs/reports/current/2026-12-05_phase_harmonik_trace_10s_3e.json` (Z. 473: phase_63 `dh5h1 +0.4799`), `docs/SOTA_HANDOVER.md` (Fest-F0: 0,340332→0,334823 bzw. 0,830297→0,820217), `tests/unit/test_phase_63_intermodulation_reduction.py`, `phase_63_intermodulation_reduction.py`.

**Dokumentiertes phase_63-Verhalten:** Der +0,48-Sprung ist ein **F0-Schätz-Artefakt** (173,2942 vs. 175,5033 Hz); bei festem F0 ist die phase_63-Änderung −0,0055/−0,0101 — kein Beleg einer neuen Harmonischen. Signalfehler behoben + gepinnt (2-D-Mono-Kollaps, stummer letzter STFT-Hop, lokaler Soft-Clip in Kontrollregionen, Träger-Dämpfung). Endexport-Repro (06.12.): zwei frische CPU-Prozesse ⇒ 0/480 000 abweichende Samples (PCM-SHA256 `4770a141…`), aber 20 vs. 27 `phases_executed`, Phase 63 beide Male verschoben — realer Reparaturbeitrag unbewiesen.

**Korrektur 2026-12-17:** Beide Dateien sind lokal vorhanden. `data/cantus_pairs/train/Music Delta - 80s Rock__clean.wav` hat 1.772.147 Frames bei 48 kHz (36,92 s; kein Chunked-Dispatch). `~/Musik/paritaet_d150/Alexander Ross - Goodbye Bolero (kompression).wav` hat 18.469.819 Stereo-Frames bei 44,1 kHz (418,82 s). Der RAM-Preflight liefert Exit 3: 54,26 GiB benötigt, 31,24 GiB installiert. Die Voranalyse erhält die native Quelle und die CLI-Normierung; der Denker und beide Fenstervergleiche arbeiten mit 48 kHz. Das Messwerkzeug bindet beide PCM-Identitäten und prüft die UV3- statt der bloßen Denker-Planungsliste. Keine Messung der Produktionsparität durchgeführt.

**Nach System-Sweep mit ausreichend RAM:** `AURIK_FORCE_CPU=1 AURIK_MODEL_DOWNLOAD=0 nice -n 10 .venv_aurik/bin/python -B scripts/paritaet_ganzsong_chunked.py --datei "<volltitel>" --fenster 60.0 180.0 --f0 173.3 --ausgang "<neuer-beleg>.json"`. Exit 0 bedeutet auswertbare Pfade, nicht zwingend identische Ergebnisse.

## 3. D-K3-170 — Energie-Erhalt: Invarianten-Text fertig, §4-Freigabe bleibt

**Verifiziert:** `backend/core/dsp/energie_erhalt.py` (gemeinsamer Makeup ±3 dB, Peak-Ceiling 0,999, deterministisch); Verdrahtung vor Strength-/Locality-Blend in phase_13:357, phase_15:359, phase_33:351, phase_34:538 (Metadatum `energie_erhalt_makeup_db`); Invarianten-Text in `docs/entwurf_phasen_invarianten_taxonomie.md` §1 Klasse A (mit Sweep-Beleg: nach Fix ≤ ±2 %).

**Messung (2026-12-16 gefahren, Haupthread):** `tests/normative/test_energie_erhalt_invariante_norm.py` (4 Verhaltens-Pins, Seeds 7/11/23/31, ≤ 2 % Bandenergie-Delta) — **bestanden** (21/21 im Gesamtlauf mit Zwicker-Suite). Ein separates `scripts/`-Messwerkzeug existiert nicht (der Norm-Test ist das Instrument).

**§4-Anforderung:** Der Makeup ist formal klangwirksam (≤ +3 dB gemeinsamer Gain) ⇒ Hör-Freigabe (§4) ist nicht durch Messung ersetzbar — die Zeile bleibt bis zur Signatur offen (kein `geschlossen`).

## 4. D-K3-175 — Psychoakustische Einheiten: Abschluss-Beweis Komponenten-Ebene FERTIG

**Verifiziert (Quelltext):** `scripts/horordnung_calibration.py:584-605` trägt Invariante 22 exakt mit den gemeinsamen Kernen (`compute_loudness_sone`, `iso_sharpness`, `compute_roughness_asper` aus `zwicker_loudness`/`zwicker_metrics`); `tests/unit/test_horordnung_invariante_22_pin.py` ratchetet die Marker; `tests/unit/test_zwicker_loudness.py:180-203` pinnt 1-kHz/40-dB = 1,0 acum und Schärfe-Dauerinvarianz (rel 0,02). Aufgezeichnete Läufe 2026-12-12: 22/22 Invarianten, 225 Unit-Tests grün, Zwicker-Suite 35/35.

**Abschluss-Beweis (Komponenten-Ebene):** Zwicker-Konsistenz = Referenzparität (sone 1,006/4,09/17,1 bei 40/60/80 dB SPL; acum 1,0166; asper 1,0192; Stille 0 sone), MoSQITo-Zahlenparität der Rauigkeit (rel ≤ 2e-16), kausale Zeitrekurrenz, Invariante 22 doppelt verdrahtet. **Neue Messung 2026-12-16 (Haupthread):** `test_zwicker_loudness.py` + `test_horordnung_invariante_22_pin.py` + Energie-Erhalt-Norm-Test = 21/21 bestanden. **Exakter Rest-Blocker (System-Ebene, separat gebucht):** Normzertifizierung gesamt, Gesamtketten-Never-worsen, Panelkalibrierung, binaurale Lautheit/LTL — keine ECMA-418-2:2025-/ISO-532-3-Behauptung ohne diese.

**Register-Textvorschlag (Status → `geschlossen` mit Grenz-Klausel):** Komponenten-Ebene geschlossen; System-Ebene separat (→ D-K3-169 B4/A4); keine ECMA-418-2-Behauptung.

## 5. D-K3-174 — Literatur-Einordnung: arXiv-IDs gegen Titel VERIFIZIERT

| ID | Titel (verifiziert) |
|---|---|
| 2409.08514 | Apollo: Band-sequence Modeling for High-Quality Audio Restoration |
| 2501.04926 | FLowHigh (ICASSP 2025) |
| 2509.15140 | FCPE: A Fast Context-based Pitch Estimation Model (monophon!) |
| 2311.01616 | Adapting Frechet Audio Distance for Generative Music Evaluation |
| 2502.15602 | KAD: No More FAD! |
| 2601.04343 | Summary of The Inaugural Music Source Restoration Challenge |
| 2610.08284 | Restore, Separate, Restore: A Modular Framework for MSR |
| 2509.16342 | Similarity-Guided Diffusion for Long-Gap Music Inpainting |
| 2611.11522 | Music Inpainting with Similarity-Guided Latent Diffusion (ISMIR 2026) |
| 2607.11630 | Teaching Speech Enhancement Models to Sing |
| 2609.28683 | RESTORE: Real-time Steerable Music resTORation (Spearman 0,91–0,97) |

Kein ID-Titel-Mismatch. §0b-Geltungsbereichsklausel (R-1…R-7 = Arbeitshypothesen) im Normtext vorhanden und deckungsgleich mit den Synthese-Berichten. Kein Modellwechsel aus Abstract-Evidenz (§V7 (copilot-instructions.md)). **Register-Textvorschlag (Status → `geschlossen`).**

## 6. D-K3-169 — Audit-Triage: jeder Befund geschlossen oder begründet abgelehnt

| Befund | Triage |
|---|---|
| A2 R-1…R-7-Verallgemeinerung | Schließen — Normtext trägt Geltungsbereich (`copilot-instructions.md:582-583`) |
| A4 Panel-Simulation ≥ 90 | Ablehnen als maschinell — Panel = menschlich (§4); bleibt Panel-Aufgabe |
| B3 Severity vs. dB | Schließen — Einheiten-Brücke im Spec (`v10.306…md:22-56`, `defect_db = -50+severity*50`) |
| B4 ISO 389-7/dBFS-SPL | Schließen (Text+1 Code-Fix) — eine 100-dB-Annahme, Rest als Kalibrier-Vorbehalt |
| B5 ComfortGuard-Sharpness | Schließen (Text) — 2–5-kHz-Proxy dokumentiert; Schwellen-Panel = A4 |
| B6 SII-Proxy | Schließen (dokumentiert) — relativer Proxy, bewusst |
| C5 BMLD | Schließen (Code) — EC-Modell korrigiert; Produktions-Verdrahtung → D-K3-177 |
| C6 CD-Profil-Schalter | Schließen (Code) — Schalter entfernt, Onset-Metrik 0,35-Schwelle verifiziert (`cd_noise_profile.py:267-336`) |
| C7 Sharpness 8192 | Schließen (Code) — Ganz-Titel-Mittelung |
| D1 Fade-Widerspruch | Schließen (Text) — Norm an Code angepasst; Fades 2/8 ms bewusst |
| D2 Onset-Guard Spec 13 | Schließen (Text) — §13.5.3 korrigiert |
| E1 Real-Audio-Gate | **Nicht jetzt schließbar** — 4 rote Tests lesen echte Werte (non_degraded_export_rate 0,137 < 0,5; runtime_factor 38× > 12; 0/10 externe Fälle; UAT 18 Tage alt); nur frische Läufe (Volltitel, ≥ 10 externe Fälle, frische UAT) schließen, nie Lockern — bleibt als eigene offene Buchung |

**Register-Textvorschlag:** D-K3-169 bleibt `offen` mit Blocker = ausschließlich E1 (frische Real-Audio-/Benchmark-Läufe; `tests/normative/test_real_audio_restoration_quality_gate.py` bleibt bewusst rot, bis diese vorliegen); die Triage-Tabelle ist der Beleg.

## 7. D-K3-153 — N7–N12: Entscheidungsvorlage (alle sechs zur Annahme empfohlen)

| Norm | Empfehlung | Verifikation |
|---|---|---|
| N7 Abnahme-Tiers | Annehmen | Hook `aurik-abnahme-tier` in `.pre-commit-config.yaml:702` |
| N8 Build-Identität | Annehmen | `beleg_identity.py`; Ratchet-Baseline ehrlich neu (257) |
| N9 Worktree/Evidenz je Agent | Annehmen | AGENTS.md §3, getrackt-first |
| N10 type-ignore-Politik | Annehmen | Ratchet 3931/misc 176 |
| N11 Bridge-Alles-Pfade | Annehmen | 34 Duplikate; 2 Tier-1-Paare unifiziert; Allowlist 34; 50/50 Norm-Tests |
| N12 Doku-Zahlen + Test-Güte-Ratchet | Annehmen | Hook `aurik-doc-consistency` (Config Z. 590), Baseline 0 tote Links |

**Empfehlung gesamt: alle sechs annehmen; kein Rollback-Kandidat.** Formaler Vollzug = Maintainer-Freigabe (👤) — die Zeile bleibt bis dahin `offen` (Blocker: Freigabe der Vorlage).

## 8. D-K3-94 — FlashSR: Entscheidungsvorlage mit markierter Empfehlung

| Option | Bewertung | Empfehlung |
|---|---|---|
| (1) HF-Residual-Training (Passband einfrieren) | passband-sicher gemessen (−0,03/−0,08 dB); never-worsen konstruktiv; Checkpoints vorhanden; GPU-Fenster ≈ 40 h | Technischer Favorit bei GPU-Fenster |
| (2) Musik-trainiertes BWE (FLowHigh/Apollo-Klasse) | Musik-Domäne; behebt Vocoder-Ursache nicht automatisch; §III.9-Parität Pflicht | Nur als Fallback |
| (3) F4 zurückstellen + deterministischer SBR-Kern (Phase 06) | Kein GPU-Fenster, kein Flag-Flip, deterministisch (§G5), kein Produktionsrisiko (HFExtender ohne externe Aufrufstelle) | **Sofort-Entscheidung: annehmen** |

**Markierte Empfehlung:** (3) jetzt buchen (`bewusst-akzeptiert`); (1) als Folgeweg bei freiem GPU-Fenster mit neuem HF-SDR-Gate (Seed 42, `verify_flashsr_d3_gate.py` erweitern); (2) nur, wenn (1) scheitert. Ein Deploy ist klangwirksam ⇒ §4-Hör-Instanz.

## (c) Nicht-maschinell abschließbare Schritte

1. D-K3-97 Schritt 3 (Detektor-Untergrenze 0,85) und D-K3-170 §4-Freigabe — Hör-Instanz, nie maschinell.
2. D-K3-169 E1 — frische Real-Audio-/Benchmark-Läufe (Rechenfenster, ≥ 10 externe Fälle, frische UAT).
3. D-K3-150 — RAM für den Ganzsong-Pfad bereitstellen; keine zwei Chunked-Läufe vergleichen.
4. D-K3-153 — Maintainer-Freigabe der sechs N7–N12-Annahmen als formaler Vollzug.
5. D-K3-94-Option-(1) — GPU-Fenster; §4 je Deploy.

**Verifikations-Story:** Quelltext/Belege inspiziert wie oben; 11 arXiv-IDs gegen Titel verifiziert (Web-Abruf). Messungen im Haupthread nachgeholt: Energie-Erhalt-Norm-Test + Zwicker-Suite + Invariante-22-Pin = 21/21 bestanden (2026-12-16). Kein Sweep, keine GPU, kein Flag-Flip.
