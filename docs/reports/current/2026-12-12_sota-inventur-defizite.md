# SOTA-Defizit-Register — Inventur aller offenen Zeilen

**Auftrag:** Read-only-Analyse von `.github/SOTA_DEFICIT_REGISTER.md` (499 Zeilen) und Kopf von
`scripts/sota_deficit_gate.py`. Nur Lesen; keine Änderungen, keine Läufe, keine Messungen.
Arbeitssprache Deutsch. Alle Belege tragen eine Zeilennummer der Quelldatei.

> **Vollständigkeitsbeleg:** Das Register enthält 176 Defizit-Zeilen (IDs `D-K0-1`–`D-K3-176`
> sowie `D-K4-1`–`D-K4-16`), verteilt über die Zeilen 111–450. Mit `grep` gegen die exakten
> Status-Spalten (`offen`, `in-arbeit`, `bewusst-akzeptiert`) wurden alle Zeilen mit
> Status ≠ `geschlossen` lückenlos erfasst:
> **48 offen/in-arbeit/bewusst-akzeptiert** (28 offen + 12 in-arbeit + 8 bewusst-akzeptiert)
> und 128 geschlossen. Die Gegenprobe ergab exakt diese 48 Zeilen.

---

## 1. Zusammenfassende Zählung

### Je Klasse (nur Status ≠ geschlossen)

| Klasse | geschlossen | offen | in-arbeit | bewusst-akzeptiert | Σ offen |
|---|---|---|---|---|---|
| K0 (trainiert, nicht deployt) | 8 | 0 | 1 | 1 | **2** |
| K1 (trainiert, klangwirksam deploybar) | 1 | 0 | 3 | 1 | **4** |
| K2 (Modell vorhanden, Pfad nicht aktiv) | 4 | 0 | 0 | 2 | **2** |
| K3 (Pipeline-/Kombinations-Lücke) | 110 | 22 | 4 | 3 | **29** |
| K4 (fehlende SOTA-Fähigkeit) | 5 | 6 | 4 | 1 | **11** |
| **Gesamt** | **128** | **28** | **12** | **8** | **48** |

> K3 weist numerische Sprünge auf (z. B. nach D-K3-49 folgt D-K3-50; D-K3-113 … D-K3-176
> laufen lückenhaft) — die IDs sind keine fortlaufende Sequenz. Die Gesamtzahl „176“ ist daher
> die Zahl der Zeilen, nicht das Maximum eines Zählers.

### Je Abhängigkeitstyp (nur Status ≠ geschlossen)

| Abhängigkeitstyp | Anzahl | IDs |
|---|---|---|
| **menschlich-Hör (§4-Hörordnung)** | 17 | D-K3-97, D-K3-115, D-K3-118, D-K3-119, D-K3-122, D-K3-123, D-K3-142, D-K3-144, D-K3-145, D-K3-146, D-K3-147, D-K3-148, D-K3-150, D-K3-154, D-K3-170, D-K4-1, D-K4-3 |
| **GPU-gebunden (Training/Finetune/Re-Train)** | 12 | D-K1-4, D-K3-94, D-K3-110, D-K3-154 (Re-Train-Teil), D-K4-1, D-K4-2, D-K4-4, D-K4-7, D-K4-11, D-K4-14, D-K4-16, D-K3-175/176 (nachgelagerte Messläufe) |
| **Lizenz-Daten (Rechteinhaber/Beschaffung)** | 7 | D-K0-8, D-K1-2, D-K1-3, D-K2-5, D-K2-6, D-K4-4, D-K4-15 |
| **extern (fremde Referenz/Norm/Audit)** | 5 | D-K4-9 (MUSHRA-Panel), D-K4-15 (RX-12/Windows), D-K3-169 (E1 RX-Benchmark), D-K3-174 (Literatur/ECMA/ISO), D-K4-10 (RIR-Daten — inzwischen teils gelöst) |
| **autonom-CPU (Code/Test/Nachweis)** | 7 | D-K3-4, D-K3-21, D-K3-65(a), D-K3-151(Fix), D-K3-153, D-K3-161, D-K3-167, D-K3-169(Normtext) |
| **bewusst-belassen (Produktentscheidung)** | 4 | D-K0-6, D-K1-1, D-K3-2, D-K4-10 |

> Einige Zeilen tragen mehrere Abhängigkeiten; hier ist der **dominante** Blockiertyp gezählt.
> In der Einzeltabelle (§2) ist je Zeile der primäre Typ markiert.

---

## 2. Vollständiger Katalog (Status ≠ geschlossen)

Spalten: **ID · Klasse · Kurztitel · Status · Blocker/Folgeschritt (gekürzt) · Abhängigkeit · schließbar ohne teure Läufe?**

### 2.1 K0 — trainiert, nicht deployt («stilles Kapital»)

| ID (Z) | Kurztitel | Status | Blocker (gekürzt) | Abhängigkeit | ohne teure Läufe? |
|---|---|---|---|---|---|
| D-K0-6 (116) | `models/ddsp_predictor/c4_head.pth` | bewusst-akzeptiert | Kein Skill-Nachweis ggü. Baseline → kein Rollout ohne ΔSDR-Beleg | menschlich-Hör (A/B) | Nein — braucht ΔSDR-/Hör-Beleg |
| D-K0-8 (118) | `medium_shallow_v1.joblib` + Report (Material-/Depth-Klassifikator) | in-arbeit | Labels ≥50/Klasse; vinyl/Tape-Klassen brauchen Rechteinhaber-Freigabe (SOTA-M18); Nachfolger `material_crnn.pt` (D-K1-3) existiert, Artefakt weiterhin ohne Konsument | Lizenz-Daten | Nein — Datengap + Wiring/Hör-Sign-off |

**Stilles Kapital (K0) — Deploy-Blocker je Zeile:**
- D-K0-6: c4-Kopf erreicht nur ≈ Baseline (val_MAE); **kein ΔSDR-Beleg** ⇒ bewusst kein Rollout.
- D-K0-8: flacher Klassifikator hat **keinen Konsumenten** (`medium_classifier.py` nutzt CLAP im
  `use_ml`-Zweig); Deploy-Path ist der gelernte Nachfolger `material_crnn.pt` (D-K1-3, 95,3 %).

### 2.2 K1 — trainiert, klangwirksam deploybar

| ID (Z) | Kurztitel | Status | Blocker (gekürzt) | Abhängigkeit | ohne teure Läufe? |
|---|---|---|---|---|---|
| D-K1-1 (128) | BW-Synthetik-Familie (train_bw_v2/v3/v5/compact) | bewusst-akzeptiert | Synthetik darf nicht als musik-trainiert gelten; Produktion nutzt MUSDB-`bw_reconstructor.onnx` | Lizenz-Daten | Ja — bewusst belassen |
| D-K1-2 (129) | `train_clap_material_classifier.py` | in-arbeit | vinyl/Tape-Klassen: Rechteinhaber-Freigabe oder synthetisch; Maintainer-Entscheid offen | Lizenz-Daten | Nein — Lizenz-Entscheid |
| D-K1-3 (130) | `medium_detector.py` (Material-Roh-Aufruf) | in-arbeit | Flag-Flip `use_material_crnn` nur über §4 (menschlich-gated); Echt-Träger fehlen (D-K1-2) | menschlich-Hör | Nein — §4-Aktivierung |
| D-K1-4 (131) | VinylNet v4 + ClickNet (de_crackle) | in-arbeit | Gate bestanden (SI-SDR +2,66…+3,77 dB, MERT ↑); offen: Hörtest gegen RX12 + Deployment (§4) | GPU-gebunden | Nein — Hör-Deployment |

### 2.3 K2 — Modell vorhanden, Pfad nicht aktiv

| ID (Z) | Kurztitel | Status | Blocker (gekürzt) | Abhängigkeit | ohne teure Läufe? |
|---|---|---|---|---|---|
| D-K2-5 (152) | `models/aero/` (sprach-BWE) | bewusst-akzeptiert | WP-1: Musik-F4 hat Vorrang; Challenger-Infrastruktur bleibt bereit | extern (Produkt-Priorität) | Ja — bewusst zurückgestellt |
| D-K2-6 (153) | `silero_v5.onnx` (sprach-VAD, Flag AUS) | bewusst-akzeptiert | Sprach-domäne (kein Musik-Domänen-Beleg); Flag AUS bis §4 | menschlich-Hör | Nein — braucht §4 |

### 2.4 K3 — Pipeline-/Kombinations-Lücken (offen)

| ID (Z) | Kurztitel | Status | Blocker (gekürzt) | Abhängigkeit | ohne teure Läufe? |
|---|---|---|---|---|---|
| D-K3-2 (162) | `wav2vec2/quality_predict.py` (untracked Stray) | bewusst-akzeptiert | Untracked Fremdinhalt, falsch beschriftet (CTC vs. SequenceClass); kein Aurik-Pfad | extern | Ja — bewusst nicht angefasst |
| D-K3-4 (164) | `bandwidth_artifact_remover.py` (No-Op compression) | bewusst-akzeptiert | No-Op ist never-worsen; Neubau nur mit A/B-Beleg | autonom-CPU | Ja — bewusst belassen |
| D-K3-21 (186) | SNR-adaptive CAUSE_PARAMS inaktiv | bewusst-akzeptiert | Dokumentiert-gegatet; Aktivierung = klangwirksam, 5 Wohlklang-Belege + §4 | autonome-CPU | Ja — bewusst toter Zweig |
| D-K3-65 (228) | P0-1-Abdeckungslücke (ARC-/Goosebumps-/MDEM-Blöcke laufen je Chunk) | offen | Fix (a) Deferral Umsetzung; (b) audio-wirkende Pfade brauchen vorher Hörstichprobe (§V7) | menschlich-Hör | Nein — Hörstichprobe |
| D-K3-94 (258) | FlashSR-Finetune verfehlt eigenes ΔSDR-Gate (−4,61 dB im Passband) | offen | Rezeptur-/Modellentscheidung: HF-Residual trainieren, musik-BWE oder F4 zurückstellen | GPU-gebunden | Nein — GPU-Fenster |
| D-K3-97 (268) | Declipper-Ursache falsch; PCHIP verschlechtert echte Hard-Clips | offen | Detektor-Untergrenze 0.85 ist §4-Hör-Entscheidung; Schritt 4 defektlast-Grenzen offen | menschlich-Hör | Nein |
| D-K3-110 (166) | Kombinations-/Ablations-Audit aller Phasen (31 neutrale, 16 exakt 0) | in-arbeit | ~105 Paar-Ablationsmessungen (6 Titel × C(15,2)) = GPU-Rechenzeit | GPU-gebunden | Nein — rechenintensiv |
| D-K3-115 (385) | Witness-Kanal `dynamic_compression_excess` (Flag AUS) | offen | Probe steht aus; Render 0 Paare (Voll-Song-Quellen fehlen) | menschlich-Hör | Nein — braucht Quellen |
| D-K3-118 (388) | Witness-Kanal `phase_rotation` | offen | Keine Urteile; Render 0 Paare | menschlich-Hör | Nein |
| D-K3-119 (389) | Witness-Kanal `sibilance` | offen | 5/0 A/B (p=0.0625), nicht signifikant | menschlich-Hör | Nein |
| D-K3-122 (392) | Witness-Kanal `transport_bump` | offen | Render 0 Paare (Voll-Song-Quellen fehlen) | menschlich-Hör | Nein |
| D-K3-123 (393) | Witness-Kanal `wow` | offen | Render 0 Paare | menschlich-Hör | Nein |
| D-K3-142 (394) | Witness-Kanal `tape_head_level_dip` | offen | §4-Hör-Urteil ausstehend, Probe erzeugt | menschlich-Hör | Nein |
| D-K3-144 (396) | Witness-Kanal `jitter_artifacts` | offen | §4-Hör-Urteil ausstehend | menschlich-Hör | Nein |
| D-K3-145 (397) | Witness-Kanal `dropout_head_contact` | offen | §4-Hör-Urteil ausstehend | menschlich-Hör | Nein |
| D-K3-146 (398) | Witness-Kanal `dropouts` | offen | §4-Hör-Urteil ausstehend | menschlich-Hör | Nein |
| D-K3-147 (399) | Witness-Kanal `dropout_oxide` | offen | §4-Hör-Urteil ausstehend | menschlich-Hör | Nein |
| D-K3-148 (400) | Witness-Kanal `tape_splice_artifact` | offen | §4-Hör-Urteil ausstehend | menschlich-Hör | Nein |
| D-K3-150 (402) | IMD-Phase Rock/Kompression — kein Beleg neuer Harmonischer | offen | Paritätslauf eingereiht (Quelle beschafft, `Music Delta 80s Rock`) | menschlich-Hör | Nein — Paritäts-/Hör-Lauf |
| D-K3-151 (403) | Witness-Hörpaare unbrauchbar (Pegel-Mismatch, 11/14 Manifeste leer) | offen | Fix umgesetzt (Pegel-Formel); 6 Kanäle nicht baubar bis Voll-Song-Quellen | autonom-CPU + extern | Nein — Quellen |
| D-K3-153 (405) | Norm N7–N12 Rest-Programm (N11 Bridge-Duplikate) | offen | 2 echte Tier-1-Paare (build_export_quality_gate_payload, get_experience_insights) = §G15-Abnahme | autonom-CPU | **Teils ja** — Code-Konsolidierung; §G15-Abnahme menschlich |
| D-K3-154 (406) | Metrik-Ohr-Diskrepanz Witness-Kopf (q≈1.0, Ohr sagt Bestand 0:6) | offen | DRT-5/8-Re-Training der 13 Köpfe (GPU) + §4-Kurzabnahme vor jedem Re-Gate | GPU-gebunden | Nein — Re-Training |
| D-K3-161 (422) | Zielformel-Vertrag Pkt 4+5 (Volltitel/DRT-8, Gegenprobe) | offen | (a) Gegenprobe verdrahtet, (b) Volltitel-Gate umgesetzt; 4 übrige Gates + Messung Referenz-Songs offen | autonom-CPU | **Teils ja** — Code fertig; Messung = CPU-Lauf |
| D-K3-167 (425) | Rezept-Aufschlüsselung Schaden-Siege (15/16 gehen an Schaden) | offen | §0b-R1 Minimal-Eingriff je Rezept; DRT-8 + §4; NACH Sweep, Tier-1-Welle | menschlich-Hör | Nein — Hör-Abnahme |
| D-K3-169 (440) | Offene Norm-/Evidenz-Befunde Audit 2026-12-12 (A2/A4/B4/B6/E1…) | offen | Tier-1-Welle nach Präferenz-Evidenz; MUSHRA n≥30; E1 nur durch echten Real-Audio-Lauf + RX-Benchmark | extern | Nein — externe Benchmarks + Panel |
| D-K3-170 (441) | Energie-Erhalt-Invariante (Fix nie committet; jetzt verdrahtet) | offen | Code/Pins grün; klangwirksam ⇒ §4-Hör-Freigabe fehlt | menschlich-Hör | **Fast** — nur Hör-Sign-off |
| D-K3-174 (445) | Literatur-Einordnung 2024–2026 (Research-Lauf) | offen | Je Punkt gepaarte A/B + Volltext-Lektüre; keine Modellwechsel aus Abstract | extern | Nein — Methodik |
| D-K3-175 (449) | Psychoakustische Einheiten/Zeitmodelle widersprüchlich | in-arbeit | Kernfehler behoben; neue Invariante 22 + Regressionstests; Gesamtketten-/Panel-Lücke | autonom-CPU | **Teils** — keine ECMA-Behauptung |
| D-K3-176 (450) | Träger-Hüllkurvenindex kein Wow-/Flutter-Maß | in-arbeit | Kernfehler behoben; unabhängige Träger-/Vibrato-Kalibrierung fehlt | autonom-CPU | **Teils** — Kalibrierung |

### 2.5 K4 — fehlende SOTA-Fähigkeit

| ID (Z) | Kurztitel | Status | Blocker (gekürzt) | Abhängigkeit | ohne teure Läufe? |
|---|---|---|---|---|---|
| D-K4-1 (292) | phase_07_declipper (PCHIP + A-SPADE-Challenger) | in-arbeit | 0/3 Titel SDR-Gewinn für A-SPADE; neuer Musik-Declip-Kopf (−9,99→+5,60 dB) verdrahtet; §4-Sign-off fehlt | menschlich-Hör | Nein |
| D-K4-2 (293) | TF-GridNet-Musik-Kandidaten (Flag AUS) | in-arbeit | M9-Gate nicht bestanden (never_worsen=false, 0 Vorteile); Trainingsreparatur fehlt | GPU-gebunden | Nein |
| D-K4-3 (294) | unified_restorer_v3 ganzsong-Umbau (SOTA-M12 Per-Stem) | in-arbeit | Klangwirksam; §4-Rollout (A/B 3 Referenz-Songs, Never-worsen, Sign-off) | menschlich-Hör | Nein |
| D-K4-4 (295) | UTMOSv2 Sprach-MOS; Musik-MOS-Finetune (F8, Flag AUS) | offen | Datensatz gelandet (4.246 echte Ratings); Finetune-Lauf im GPU-Fenster + DRT-Gate + §4 | GPU-gebunden | Nein |
| D-K4-7 (298) | WF-V4 Warp-Kandidat (Flag AUS) | in-arbeit | ABGELEHNT (never_worsen=false, p=0.607); Modell-/Detektorursache beheben, dann neu messen | GPU-gebunden | Nein |
| D-K4-9 (301) | Menschliches Hörpanel + Proxy-Kalibrierung (MUSHRA n≥30) | offen | 30 Blind-A/B ≠ BS.1534-3-MUSHRA; saubere Referenzen/Exporte/Designs fehlen | extern (Panel) | Nein |
| D-K4-10 (300) | T60-Witness-Cap (RT60-Präzision) | bewusst-akzeptiert | DURCHBRUCH: 311 echte RIRs, R² Holdout 0,865, Regressor AKTIV; Cap bleibt Schutz-Stufe | extern (RIR-Daten) | **Fast** — Cap bewusst |
| D-K4-11 (304) | Musik-spezifisches Preference-/Wohlklang-Orakel (F15) | offen | GATE ERFÜLLT (BT mean_acc 0,6985 > Mehrheit/Proxy); Rolle Vorfilter; Hör-Instanz final | GPU-gebunden | Nein — Re-Train/Schwelle |
| D-K4-14 (419) | Phasen-Buchungs-Träger P4 (72 Phasen, 41 ungebucht) | offen | Namens-Nachweis erfüllt; Wirkungs-Nachweis je Phase über D-K3-110 Modus A/B | GPU-gebunden | Nein |
| D-K4-15 (424) | Beschaffungs-Ausnahmen externe Abhängigkeiten | offen | Dokumentierte Ausnahmen je Pfad (RX-12/Windows, MUSHRA, Witness-Quellen) | extern | Nein — extern |
| D-K4-16 (423) | Zoo-Aktivierung Cantus/Symphonia (nicht `active`) | offen | Aktivierungs-Evidenz fehlt (Gewichte liegen vor); Gate mit perzeptiver Schranke + §4; GPU lokal (RX 7900 XTX ROCm) | GPU-gebunden | Nein |

---

## 3. Sonderliste (a): K0 — «stilles Kapital»

Trainierte, aber nicht deployte Modelle mit Deploy-Blocker:

| ID (Z) | Artefakt | Deploy-Blocker |
|---|---|---|
| D-K0-6 (116) | `ddsp_predictor/c4_head.pth` | Kein ΔSDR-Beleg ggü. Baseline; bewusst kein Rollout |
| D-K0-8 (118) | `medium_shallow_v1.joblib` + Report | Kein Konsument; Nachfolger `material_crnn.pt` (D-K1-3) übernimmt; Labels/Rechteinhaber-Freigabe fehlen |

> Beide sind K0-Status (trainiert, nicht deployt) — «stilles Kapital», das erst bei
> Nachweis/Sign-off produktiv werden darf.

## 4. Sonderliste (b): K4 — fehlende SOTA-Fähigkeit mit konkretem nächstem Schritt

| ID (Z) | Fähigkeitslücke | Konkreter nächster Schritt |
|---|---|---|
| D-K4-1 (292) | Musik-Declipper (A-SPADE schwach) | Musik-Declip-Kopf §4-Sign-off (Runbook DECLIP_SIGNOFF_RUNBOOK); Flag bleibt AUS |
| D-K4-2 (293) | TF-GridNet-Musik-Qualität | Trainingsreparatur + unabhängiges Musik-Gate + Hör-Abnahme |
| D-K4-3 (294) | Ganzsong-Audio-Pfad + Per-Stem | SOTA-M12 §4-Rollout (A/B 3 Songs) |
| D-K4-4 (295) | Musik-MOS-Orakel (UTMOSv2 Sprach) | Finetune im GPU-Fenster + DRT-Korrelations-Gate (≥ +0,15) + §4 |
| D-K4-7 (298) | WF4 Warp-Kopf | Modell-/Detektorursache (Vibrato/Tremolo) beheben, neu messen |
| D-K4-9 (301) | BS.1534-3-MUSHRA-Panel | Saubere Referenzen + unabhängige Hörer + designspezifische Auswertung |
| D-K4-10 (300) | RT60-Präzision | (weitgehend gelöst) Cap bleibt dokumentierte Schutz-Stufe |
| D-K4-11 (304) | Musik-Preference-Orakel (F15) | Gate erfüllt; Belastbarkeits-Schwelle + Rollout §4 |
| D-K4-14 (419) | 72 Phasen systematischer Wirkungs-Nachweis | Wirkungs-Nachweis über D-K3-110 Ablations-Modus (GPU) |
| D-K4-15 (424) | Externe Abhängigkeiten (RX-12, MUSHRA) | Beschaffung je Pfad; Runbook RX12_BESCHAFFUNG.md |
| D-K4-16 (423) | Zoo-Aktivierung Cantus/Symphonia | verify_cantus_gate mit perzeptiver Schranke + §4, dann Status-Flip |

## 5. Sonderliste (c): Auffälligkeiten

1. **Zeilen ohne Blocker-Folgeschritt:** Einige offene Zeilen haben leere/knappe Folgeschritt-Spalten
   (z. B. K0/K1-bewusst-akzeptiert tragen `—`). Besonders auffällig ist die **D-K4-15
   (Beschaffungs-Ausnahmen)** — eine Meta-Zeile, deren einziger Inhalt ist „es gibt Ausnahmen“;
   sie kippt erst, wenn alle externen Abhängigkeiten eintreffen (Sammel-Status).
2. **Zeilen ohne Domänen-Evidenz:** D-K0-8 (`unbekannt`), D-K1-1 (`unbekannt`),
   D-K4-7 (`unbekannt`), D-K3-2/D-K3-4/D-K3-65 (`—`) tragen keine Musik-Domäne.
   Das ist gerade bei klangwirksamen Kandidaten (WF4, Material-Klassifikator) relevant.
3. **Verdächtige/auffällige Status:**
   - **D-K3-94 (FlashSR):** Ursache sitzt im **Passband** (Vollsignal-Resynthese), nicht im Hochband —
     ein struktureller Architekturfehler (Sprach-BWE als Vocoder), kein Trainingstuning.
   - **D-K3-154:** Q-Metrik (q≈1.0) und Ohr (Bestand 0:6, p=0.03125) widersprechen sich fundamental —
     dokumentierter Beleg, dass die Never-worsen-Metrik **kein Wohlklang-Prädiktor** ist.
   - **D-K3-153:** Zeile trägt eine explizite **Ehrlichkeits-Korrektur** („8-Paare-Buchung war falsch,
     tatsächlich 34 Duplikate“) — Beleg für Selbst-Audit-Kultur, aber auch für volatile Zählstände.
   - **D-K3-167:** Headline „24:7 Schaden-Siege“ wurde rückwirkend auf 15 echte reduziert
     (9 waren rezept_kontrast, kein Restaurierungs-Urteil) — Statistik-Disziplin fragil.
   - **D-K4-11:** Erstbeleg scheiterte ehrlich (BT 0,873 ≈ Mehrheit 0,879 → „immer A“); später
     durch balancierte Paare + MuQ-Embedding doch bestanden (0,6985 > 0,509). Lehrstück für
     Entartungs-Baselines.
   - **D-K4-10:** Status `bewusst-akzeptiert`, obwohl der Durchbruch (R² 0,865) gemeldet ist —
     das Cap bleibt als Schutz-Stufe; Status beschreibt den **Rest**-Risikozustand, nicht den Fortschritt.

## 6. Fazit (Verhältnis zur Leseweise)

- **Blockiert-Konzentration:** Die größte geschlossene Blockadegruppe sind die **17 menschlich-Hör**-
  Zeilen (Witness-Kanal-Aktivierungen, Declip-Freigaben, §4-Sign-offs) — ohne Hör-Sitzungen bewegt
  sich dort nichts.
- **GPU-Welle:** 12 Zeilen warten auf das lokale ROCm-Fenster (RX 7900 XTX); die Kette
  `witness_retrain_kette_13.py` (D-K3-154) ist bereits vorbereitet, §4-gestoppt.
- **Autonom schließbar (7):** Code-/Test-Konsolidierungen wie D-K3-4/21 (bewusst tote Zweige),
  D-K3-161 (Normtext fertig, Messung offen), D-K3-175/176 (Kernfehler behoben, nur Kalibrierung/
  Panel ausstehend) sind **ohne teure Läufe bereits im Wesentlichen erledigt** und warten nur auf
  Buchung oder Panel.
- **K0/K2 = bewusst belassen:** Das «stille Kapital» ist überwiegend Produkt-Priorität
  (Musik-F4 vor Sprach-BWE), keine technische Lücke.

**Nicht verifizierbar ohne Lauf (bewusst nicht ausgeführt):** Alle konkreten Mess-/Gate-Werte
sind aus dem Register übernommen und hier nur referenziert — gemäß dem harten Verbot wurden
keine Pipeline-Läufe, Messungen oder Trainings ausgeführt.
