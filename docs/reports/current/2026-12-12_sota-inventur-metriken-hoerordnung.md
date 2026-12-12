# SOTA-Inventur: Metriken & Hörordnung — Stand 2026-12-12

Read-Only-Quellenanalyse; keine Läufe/Messungen (Mess-Watchdog unberührt).
Hinweis: `backend/core/dsp/musik_mos.py` existiert nicht — kanonische v1-Quelle ist
`plugins/musik_mos_plugin.py`; unter `backend/core/dsp/` liegt nur `musik_mos_v2.py`.
(Dieser Bericht wurde vom Worker inline geliefert und vom Manager unverändert persistiert.)

## 1. Metrik-Katalog

| Metrik | Zweck | Zertifizierungsstatus | JND/Schwellen | Konsumenten im Produktionspfad (grep-belegt) |
|---|---|---|---|---|
| musik_mos v1 (`plugins/musik_mos_plugin.py`) | Referenzfreie Musik-Qualität MOS 1–5, höher=besser; 5 handkodierte Komponenten q_rausch/q_tonal/q_clip/q_hf/q_dyn (Docstring Z. 3–27, `GEWICHTE` Z. 39) | **Zertifiziert (Richtung)**: Spearman 0,9487 je Material, `richtungssicher=true` (`docs/reports/current/qualitaetsmetrik_richtungszertifikat.json:42`) | JND 0,05 MOS (`JND_TOLERANZ`, `wohlklang_zeuge.py:63`) | `wohlklang_zeuge._musik_mos` (Z. 161) → `unified_restorer_v3.py:24952/46975/49997` (alle 3 UV3-Pfade); `ohr_prior.py:125` → `ohr_brief.py` → UV3 (`unified_restorer_v3.py:18590`) + `strategie_denker.py:471–509`; `perzeptive_schranke.mos_volltitel_median`; Trainer `--lambda-mos` |
| defektlast (`wohlklang_zeuge.py:83`) | Defekt-Index (Clip-Statistik, Spektral-Flatness, HF-Verlust), höher=schlechter, 16384-Samples-Fenster | **Zertifiziert (Richtung)**: Spearman 0,9487 (`…zertifikat.json:26`); Grenzen dokumentiert in `docs/reports/current/2026-11-11_defektlast_zertifikatsgrenzen.md` (0,34-s-Fenster, Sättigungs-Blindheit, D-K3-95/97) | JND 0,05 | Wie musik_mos über `messe_wohlklang_zeuge` (Z. 173)/`zeuge_meta` (Z. 282); `ohr_prior.py:131`; B3-Skripte (`b3_stufenmessung.py`, `b3_komposition_suche.py`) |
| wohlklang_zeuge (Modul) | Dauer-Wohlklang-Zeuge je Lauf: Deltas musik_mos/defektlast + Sättigungs-/Jitter-Zweitkanäle, `gerichteter_fall`, DRT-10-Verdikt (`drt10_verdict_in_metadata` Z. 309), DRT-14-Bericht (`reparatur_nachweis_bericht` Z. 363) | musik_mos/defektlast zertifiziert (s. o.); Sättigungs-/Jitter-Kanal **Report-Only, nicht zertifiziert** (§G191); Bit-Identität zur Mess-Referenz Test-gepinnt (Docstring Z. 40–44) | `JND_TOLERANZ = 0.05` (Z. 63), EINE Quelle für B3 + Produktion | UV3: `unified_restorer_v3.py:24952, 46975, 48871–48901, 49997–50033`; schreibt `metadata["wohlklang_zeuge"]`, DRT-10 markiert `degraded` |
| defekt_delta (`backend/core/dsp/defekt_delta.py`) | Regionen-Delta schaden→restauriert→clean je Defektklasse; Q = Δ(schaden→rest.)/Δ(schaden→clean) (Docstring Z. 1–22) | **Report-Only, KEIN Richtungszertifikat** (offen: D-K4-9); `defektlast_lang` überträgt das Zertifikat ausdrücklich nicht (Z. 74–85) | `_JND` = 0,05 (Import Z. 30); `REPARATURQUOTE_ZIEL = 0.5` (Z. 52); Kanal-JNDs 0,02 (Z. 157–163) | Produktion: nur LESER `wohlklang_zeuge.py:380` (`meta["defekt_delta"]`); Schreib-/Messpfad nur in Skripten: `scripts/bewerte_defekt_delta.py:64/135/165`, `bewerte_in_sample_q.py:40`, `bewerte_klassen_kopf.py:34`, `erstelle_klassen_paare.py:102`; DRT-14-Verdrahtung geprüft in `scripts/compliance/drt_contract_gate.py:180` |
| ohr_prior (`backend/core/dsp/ohr_prior.py`) | Persönliches Hör-Orakel P(A gewinnt), Bradley-Terry über 7 Features (musik_mos, defektlast, roughness, sharpness, loudness, fluctuation, sii) | Kein Richtungszertifikat nötig; **1-Hörer-2AFC-Kalibrierung** n=150 (2026-11-28); **Artefakt `models/ohr/ohr_prior.json` fehlt im Worktree** (`models/ohr/` existiert nicht) | Prior-Gewichte `[0.40, 0.30, 0.05, 0.04, 0.08, 0.03, 0.10]` (Z. 75); Pseudo-Count 10, Seed 42; Schema `/2` fail-closed, `/1` wird abgelehnt (Z. 225–233) | `ohr_brief.py:34/38/165–208` (zentrale Quelle) → UV3 (`unified_restorer_v3.py:18590–18592`) + `strategie_denker.py:471–509`; ohne Artefakt Default-Pfad bit-identisch |
| musik_mos_v2 (`backend/core/dsp/musik_mos_v2.py`) | Lernfähiger v1-Klon (5-Feature-Kopf + Sigmoid), BT-lernbar, ONNX-Export; Prior = v1-Gewichte ⇒ bit-identisch zu v1 (Docstring Z. 1–17) | **Nicht zertifiziert, nicht deployt** — Einsatz erst nach neuem Richtungs-Zertifikat + B3 (Z. 20–22) | v2-Prior = v1-Gewichte (Z. 35) | **Kein Produktionskonsument** (nur `tests/unit/test_musik_mos_v2.py:13`); `FILE_REGISTRY.md:168` bestätigt „v1 bleibt aktiver Zeuge" |

### 1.1 Zertifikat-Belege (ehrliche Zahlen)

- Beleg `docs/reports/current/qualitaetsmetrik_richtungszertifikat.json`: `seed 42` (Z. 3), `schwelle 0.8` (Z. 4),
  Degradationsleiter Original→Overlay−18 dB→+Clipping+LP8k→+starkes Clipping+LP3k5, Material
  `cassette_1980s_wow.wav`/`reel_1940s_dropout.wav`. **Gemessen: `spearman_min = 0,9487`** für
  defektlast (Z. 26) und musik_mos (Z. 42), beide `richtungssicher: true`. Die Prosa-Angabe
  „Spearman 0,95" ist Rundung des Messwerts 0,9487. Negativzertifikate im selben Beleg:
  `pqs_dsp` spearman_min −0,8 (Z. 58–59), `utmos:utmosv2_fold_ensemble` −0,8 (Z. 74–75),
  beide `richtungssicher: false` (Grund der UTMOS-Sperre W-10).
- Erzeuger `scripts/quality_metric_direction_gate.py` (`SCHWELLE = 0.8`, Z. 41; Richtungssicher ⇔
  Spearman ≥ Schwelle auf JEDEM Material).

## 2. Hörordnungs-Ebenen 1–3 + Konfliktregel

Quelle: `.github/instructions/hoerordnung.instructions.md` (normative Spitze für Hör-Entscheidungen).

- **Grundsatz (§1, Z. 13–21):** Metriken sind **Zeugen, nicht Richter** — kein einzelner Messwert trägt
  allein Re-Run/Veto/Rollback/Phase-Strip. GPU-Backends liefern Messwerte nur paritätsverifiziert (rel ≤ 1e-3).
- **Vier Ebenen, jede dominiert die darunter (§2, Z. 53–64):** 1 Hör-Invarianten → 2 Audibility →
  3 Wohlklang-Ordnung → 4 Einladungs-Gate.
- **Ebene 1 — Hör-Invarianten (§3, Z. 66–104):** Stimm-Identität ≥ 0,92; Konsonanten-/Atem-Energie ≥ 0,85;
  Vibrato-Rate-Fehler ≤ 0,3 Hz, Tiefen-Erhalt ≥ 0,85; EmotionalArc; Atem-Zeitstruktur ≤ 10 % Änderung;
  Stereo-Abbildung: Warn ab JND 1, **Hard-Fail ab JND 2 → Rollback** (`STEREO_SAFETY_HARD_FAIL`);
  SII-Proxy Δ > 0,05 ⇒ Befund (Report-Only, Panel-Schwelle offen). Umsetzung:
  `level_1_invariants_guard.py` + zentraler Phasen-Blend in UV3 (`blend_factor < 1.0`), §SCK-R/§WBG-R-Härtefälle.
- **Ebene 2 — Audibility (§4, Z. 106–185):** Reparatur abgeschlossen, wenn Rest **unter Maskierungsschwelle − 6 dB**
  (nicht Mess-Null); Q ≥ 0,5 je DefectType; „kein hörbares Musikmaterial entfernt" ist NIE OK; Instanz
  `audibility_targets.residual_audibility` (Temporal-Masking +6 dB, Harness-Invariante 19; BMLD-Freisetzung,
  Harness-Invariante 21 — **fähig, aber noch von keinem Produktionspfad übergeben**, Z. 176);
  Ohren-Kalibrierung via `golden_ear_corpus.py`, Status `vorbelegung_hoerpanel_offen`.
- **Ebene 3 — Lexikografische Wohlklang-Ordnung (§5, Z. 186–214):** Natürlichkeit > Wärme > Klarheit > Brillanz;
  Boost eines niederrangigen Ziels darf kein höherrangiges senken (Teamwork statt Dominanz); maschineller Audit
  `WohlklangOrdnungGate` (`backend/core/wohlklang_ordnung_gate.py`); §5a konstruktive Ordnungs-Konformität
  (Voll-Rollback nur Notfall, Zähler report-only, Sweep-Ziel Verletzungen→0); §5b chirurgische Dosierung
  (SMR ≤ 0 ⇒ Erlaubnis 0, `psychoacoustic_masking_model.reparatur_erlaubnis_aus_smr`).
- **Konfliktregel (§7, ≈ Z. 353–419):** (1) Hält Ebene 1? (2) Hält eine Hör-Instanz hoch (Goosebumps ≥ 0,75 bzw.
  HPE stabil hoch)? Beides ja ⇒ widersprechende Metrik = **Messartefakt-Verdacht** (kein Re-Run/Veto/Rollback/
  Phase-Strip, Warnung + ggf. Fenster-Wiederholung). **Ebene 1 verletzt ⇒ Invariante dominiert, Hör-Instanz ohne
  Vorrang.** Ergänzungen: Zwei-Ebenen-Zeugen-Pflicht für Aktivierungen (Regions-Q UND Ganz-Titel-Zwei-Metrik);
  **Sub-JND-Sperre** für Kompositions-Kandidaten (musik_mos ≥ +JND UND defektlast ≤ −JND); Metrik-Ohr-Diskrepanz
  (2026-12-08): Hörbefund dominiert, Metrik wird hörgestützt neu kalibriert — Schranke
  `scripts/perzeptive_schranke.py::pruefe_hoerbeleg` (n ≥ 6, signifikant, Richtung Kandidat, **Gegenprobe auf
  fremdem Song Pflicht**, Docstring Z. 1–26).

## 3. Offene menschliche Kalibrierungen

| Eintrag | Was fehlt konkret | Wer entscheidet | Vorhandenes Werkzeug |
|---|---|---|---|
| **MUSHRA n ≥ 30** (D-K4-4/D-K4-11) | BS.1534-3-konforme Studie mit **≥ 30 unabhängigen Hörern**; die 30 Blind-A/B/2AFC-Urteile vom 2026-11-28 sind **kein MUSHRA** und kein Nachweis von 30 Hörern — frühere Schließung „n=30 MUSHRA" zurückgenommen (`SOTA_DEFICIT_REGISTER.md:301`; Terminologie-Korrektur in `2026-11-28_mushra_n30_ohr_prior.md:1–8`). Audit 2026-12-12 (D-K3-169): primär gepaartes 2AFC/ABX, MUSHRA ergänzend; „n" = Hörer. D-K4-4 (Register Z. 295): 4.246 Fremd-Ratings gelandet (kein MUSHRA-Ersatz), verbleibend Finetune im GPU-Fenster + DRT-Korrelations-Gate ≥ +0,15 + §4-Hör-Gate. D-K4-11 (Z. 304): Gate 2026-12-10 erfüllt (BT 0,6985 vs. Mehrheit 0,509) — verbleibend Belastbarkeits-Schwelle + Rollout + §4-Hör-Sitzung über 63 balancierte Paare | Hör-Instanz/Panel; Agent bucht erst nach Sign-off | `scripts/mushra_harness.py`, `scripts/hoerpanel_player.py`, `scripts/hoersitzung.py`, `scripts/erstelle_hoerproben.py` / `erstelle_aspade_hoerpaare.py` (deterministisch, A≠B-verifiziert); Protokoll `docs/guides/MUSHRA_STUDIENPROTOKOLL.md` |
| **D-K4-9 — Richtungszertifikat defekt_delta** | Hör-Labels für die **Regionen-Urteile** (Spearman der Q-Urteile gegen gehörte Ordnung); `defektlast_lang` trägt das Zertifikat nicht (`defekt_delta.py:74–85`); Design in `docs/reports/current/2026-11-11_defekt_delta_metrik_design.md:92`. Bis dahin darf der Witness B3-Beschlüsse nur **begleiten** (Hörordnung §7, Z. ~419; Register Z. 301) | Hör-Instanz (Panel-Urteile je Defektklasse) | `scripts/bewerte_defekt_delta.py` (Q-Erstbeleg je Klasse), `scripts/erstelle_klassen_paare.py`, Urteilsaufnahme `scripts/hoersitzung.py` |
| **Ohr-Prior-Panel** | Kalibrierung stammt von **einem** Hörer (n=150 2AFC, 2026-11-28); **Artefakt `models/ohr/ohr_prior.json` fehlt im Worktree** (`models/ohr/` existiert nicht; `.gitignore:223` ignoriert nur `.ohr_panel/`). Zusätzlich offen: Panel-Vorbelegungen `vorbelegung_hoerpanel_offen` (SII 0,05; vacil 0,25/×1,20; Stereo-JNDs; Hörordnung §3/§6) | Hör-Instanz(en); ohne Artefakt bleiben Default-Gewichte aktiv (Pfad bit-identisch) | `scripts/ohr_panel.py` (verblindete Paar-Erzeugung/Abfrage → Fit → `models/ohr/ohr_prior.json`), `scripts/ohr_kalibrieren.py`, `scripts/ab_harness.py` |
| **§4-Hör-Sign-offs** | Paket `docs/guides/MENSCHLICHE_PFADE_20261207.md:1–79`: **A1** 6 Witness-Kanäle (compression_artifacts, dynamic_compression_excess, phase_rotation, sibilance, tape_head_clog, transport_bump), **A2** 7 Kanäle (wow, tape_head_level_dip, jitter_artifacts, dropout_head_contact, dropouts, dropout_oxide, tape_splice), **A3** Musik-Declip-Kopf (`use_aspade_declipper`, ΔSDR +0,81 dB, never-worse 3/3), **B1** W-1 HF-Gain (§7-Widerspruch), **B2** BW-V5, **B3** material_crnn, **B4** N4-Dither, **C** 63 D-K4-11-Paare, **D** Maintainer N1–N12, **E** SNYK_TOKEN. Kriterium: **Klangqualität, nicht Durchgängigkeit** (D-K3-141) | Menschliche Hör-Instanz/Maintainer; Buchung nur über `flag_freigabe.py` mit Sign-off-Datei (fail-closed) | `scripts/hoer_entscheidung.py` (verblindete Abnahme, `aurik.ab_stats`-Belege), `scripts/hoersitzung.py`, `scripts/erstelle_hoerproben.py` (Proben bereits gerendert, CPU-only), `scripts/flag_freigabe.py` |

## 4. B3-Verfahren-Stand

**Maschinell abgeschlossen:**

- **Stufenmessung** `scripts/b3_stufenmessung.py` (Docstring Z. 1–26): formaler Objektivmetrik-Beschluss
  (Schema `aurik.objektivbeschluss/1`) — Paarvergleich MIT/OHNE Schalter, nur richtungszertifizierte Metriken,
  Seed-verblendet, Never-worsen (G-4), Vorzeichentest p < 0,05, B1-Fallback-Quote 0, Pfad-Wirksamkeits-Gate;
  `JND_TOLERANZ` aus EINER Quelle importiert (Z. 47). **Ergebnisse: alle ABGELEHNT auf Substanz** —
  W-1/W-4/W-5/W-6/W-7 (2026-11-04/05), W-2/W-3 (Nachmessung 2026-11-11), M4×4 (2026-11-17),
  M12-WF4/TPV2 (2026-11-11), M5-vocos (2026-11-17), A-1 (2026-11-11) ⇒ **0/13 W-Stufen aktiv, kein Flag-Flip**
  (`docs/SOTA_HANDOVER.md`, Rest-Lücken-Tabelle Zeile 6, §2b Hebel A/B).
- **Kompositions-Suche** `scripts/b3_komposition_suche.py` (Docstring Z. 1–22): deterministische
  Forward-Selection über W-2/W-3/W-9/W-13, Flags nur prozess-lokal, Ergebnis = KANDIDAT für EINE Hör-Session.
  Lauf 2026-11-11: beste Komposition W-3,W-8 **sub-JND** ⇒ Sub-JND-Sperre (Hörordnung §7): keine
  Hör-Sitzung verbraucht, Ursachen-Analyse statt Empfehlung.
- **Freigabe-Kette** `scripts/flag_freigabe.py` (Docstring Z. 1–27): Verdikt → Register-Buchung
  (D-Zeile → geschlossen) → Flag-Flip in `music_model_flags.py` → Test-Angleichung → Nach-Gates → Commit.
  **Fail-closed:** Sign-off-Datei Pflicht; nur `HOERBAR_BELEGT`/`PRAEFERENZ_BELEGT` mit `above_chance_ci95`
  und `trials_sufficient` buchbar; nur Votum FÜR den Kandidaten; richtungsblinde `/1`-Belege abgelehnt
  (Befund 2026-11-22, Z. 55–80).

**Menschlich offen:** die Hör-Verdikte selbst (Gruppen A–C, B1–B4 aus §3), §7-Widersprüche (W-1: HF-Gain
BESTÄTIGT vs. musik_mos ABGELEHNT ⇒ „Hör-Instanz entscheidet"), die MUSHRA-n≥30-Studie und die
D-K4-9-Regions-Labels. Objektivbeschlüsse sind Vor-Filter; §4-Sign-off-Messungen MÜSSEN auf den drei
Vertrags-Referenz-Songs erfolgen (Hörordnung §6, Mess-Material-Konsistenz, Z. 342–352).

## 5. Kernbefunde

1. Genau **zwei richtungszertifizierte Metriken** (musik_mos, defektlast; Spearman min 0,9487, Schwelle 0,8,
   Seed 42) — alle übrigen Kanal-/Delta-Metriken sind Report-Only. „0,95" = Prosa-Rundung von 0,9487.
2. **defekt_delta ohne Richtungszertifikat** (D-K4-9) und ohne statisch nachweisbaren Schreib-Pfad in die
   UV3-Metadaten; DRT-14-Leser existiert (`wohlklang_zeuge.py:363–410`), Einspeisung nicht verifiziert.
3. **musik_mos_v2** implementiert (Prior bit-identisch zu v1, ONNX, Paritätstest), aber bewusst nicht deployt.
4. **Ohr-Prior:** 1-Hörer-kalibriert (n=150), Artefakt fehlt im Repo ⇒ Default-Pfad bit-identisch, Orakel
   ohne Artefakt wirkungslos.
5. **MUSHRA n≥30 offen** (Widerruf dokumentiert, Register D-K4-9); der 2AFC-Befund vom 28.11. ist ein 1-Hörer-Beleg.
6. **B3-Kette maschinell komplett und ehrlich:** alle Objektivbeschlüsse bisher abgelehnt, kein Phantom-Flip;
   menschliche Sign-offs als geordnetes Paket (A1–E) vorbereitet, Proben gerendert.
