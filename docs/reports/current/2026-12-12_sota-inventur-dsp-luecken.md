# SOTA-Inventur — Lücken-Karte der DSP-/ML-Algorithmik je Defekt-Disziplin

> **Auftrag:** Lücken-Karte aus vorhandenen Belegen (keine neuen Messungen).
> **Quellen:** `docs/SOTA_HANDOVER.md` (1966 Z., vollständig gelesen),
> `docs/reports/current/` (gezielt gelesen), `.github/WETTBEWERBS_PARITAET.md`.
> **Stand der Belege:** 2026-12-12 (letztes Handover-Update, Welle 10.15.0).
> **Methodische Anmerkung:** Alle Zahlen sind den Original-Belegen entnommen und
> tragen den Dateinamen des Belegs. Der zentrale nummerische Datensatz liegt in
> der Disziplin-Tabelle von `.github/WETTBEWERBS_PARITAET.md`; Detail-Zahlen in
> den dort referenzierten `docs/reports/current/*`-Dateien.

---

## 0. Lese-Legende

- **Aktiver Produktionspfad** = die Phase/das Modul, das im Signalpfad *heute*
  wirkt (Default-Zustand, nicht der Kandidat hinter einem `use_*`-Flag).
- **Kandidat** = messbar verdrahteter, aber noch flag-gesperrter Ersatz/Ausbau.
- **Kostenklasse** des *nächsten Schritts*:
  - `autonom-CPU` — ohne GPU/Mensch autonom schließbar,
  - `GPU-teuer` — braucht das GPU-Fenster (Training/Neumessung),
  - `menschlich` — §4-/Hör-/Lizenz-/Maintainer-Freigabe,
  - `extern-RX` — DRT-16/RX-12-Vergleich (Linux-Host ⇒ extern).
- **Status-Token** (maschinell geprüft): `GESICHERT` (interner Nachweis),
  `LUECKE` (bekannte Lücke mit Schritt), `OFFEN`, `NICHT_MESSBAR`, `PARITAET`.

---

## 1. Declick (Knackser)

- **Aktiver Produktionspfad:** Bestands-DSP-Phase 08 (`transient_reparatur`) /
  Declick-Heuristik; zusätzlich Witness-Kanal `use_witness_kopf_clicks`
  **verdrahtet aber Flag AUS** (`backend/core/dsp/witness_kopf_*.py`).
- **Gemessener Stand (Register):**
  - Witness-Kanal clicks **Gate-bestanden** in der Regionen-Q-Perspektive:
    Re-Gate 2026-11-23 `q 1,1478, nw 1,0, mos +1,11 report-only` — Beleg
    `2026-11-23_witness_kopf_gate_clicks.json`.
  - **Sinn-Beweis (Ganz-Titel) verfehlt:** n=10 (signal10b, 2026-11-20)
    **2/10 besser, ΔDefektlast −0,012, ΔMOS +0,005 — Kriterium (a) verfehlt**
    (Sinn-Beweis-Befund 2026-11-18: clicks 0/3 besser, ΔMOS −0,018 neutral).
  - **Kanalsatz-A/B verloren:** 12-Kanal-Satz (2026-11-19/21) `mos 9 besser /
    17 schlechter / 19 neutral` — Analyse
    `docs/reports/current/2026-11-23_kanalsatz_ab_voll_analyse.md`.
  - **Hör-Sign-off abgelehnt (28.11.):** Lautheits-Konfundierung → vorläufig
    invalidiert, Neumessung mit pegel-gematchten 1-s-Proben offen — Beleg
    `2026-11-28_hoer_signoff_witness_clicks_abgelehnt.md`.
  - **Spätere Hör-Sitzung (D-K3-113, 2026-12-05):** clicks **8/0 (p=0,0078)**,
    Kandidat A bevorzugt — **kein Flag-Flip** (§3-Stand 2026-12-05).
    *Korrektur 2026-12-14 (D-K3-180): „A“ = Bestand; das Urteil lief teils auf
    Rechteck-Stimuli (Lade-Bug) und ist ungültig.*
- **Kandidaten:** Witness-Kopf clicks (der einzige messbar verdrahtete
  Kandidat); kanonischer ML-Declip-Kopf ist separater Pfad (siehe Declip).
- **Kandidaten-Befund:** Regionen-Gate **bestanden** (`q 1,1478`), Ganz-Titel-
  Sinn-Beweis **verfehlt** (Kriterium (a)); Kanalsatz-A/B **verloren**
  (`9/17/19`).
- **Nächster Schritt (laut Handover/Register):** Kanalsatz-A/B-Wiederholung auf
  dem aktualisierten Kanal-Satz (Regel 6) → erst dann §4-Hör-Sign-off; pegel-
  gematchte Neumessung der invalidierten Urteile.
- **Kostenklasse:** `menschlich` (A/B + §4), danach ggf. `extern-RX`.

---

## 2. Decrackle (Knistern)

- **Aktiver Produktionspfad:** Bestands-Phase 09 (`phase_09_crackle_removal`)
  mit deployter Basis `models/de_crackle/vinylnet_base_best.pt`
  (VinylNet, synthetisch trainiert).
- **Gemessener Stand (Register):**
  - **CC0-Vinyl-Leerrillen-Bank** vorhanden seit 2026-11-17
    (`data/vinyl_noise_bank/`, 6 freesound-CC0-Dateien, Manifest /2).
  - **VinylNet-Retrain** mit `--noise-bank` **FERTIG 2026-11-20**: 100/100
    Epochen, SI-SDR **14,66 → 19,55 dB**, Log `/tmp/vinylnet_resume.log`,
    Artefakt `models/de_crackle/runs/vinylnet/last.pt`.
- **Kandidaten:** VinylNet-Retrain `final_infer.pt` (musik-trainierte
  CC0-Leerrillen-Basis).
- **Kandidaten-Befund (Never-worsen-Re-Eval BESTANDEN, 2026-11-23):**
  n=16 MUSDB-Testsplit, MERT-Zeuge — Retrain gewinnt auf **allen 4
  Schweregraden**:
  - Clean (0,0): SI-SDR **14,91 → 19,54 dB** (never-worsen von „deutlich
    schädlich“ auf „neutral“ repariert);
  - sev 0,3: 15,99 → 19,76 dB; sev 0,6: 13,98 → 17,40 dB; sev 1,0:
    14,46 → 17,12 dB (MERT 0,988 → 0,997). Beleg
    `2026-11-23_vinylnet_retrain_never_worsen.md`.
  - **Ehrliche Grenze (aus demselben Beleg):** auf leichtem Knistern (sev 0,3)
    bleibt der Retrain knapp *unter* „unbearbeitet“ (19,76 vs. 20,43 dB) —
    keine Überlegenheits-Behauptung für leichte Fälle; **Klickdetektion
    (AR-Detektor) bleibt die Schwachstelle** (F1 0,009–0,094), der Gewinn
    stammt aus dem Restaurations-Kern.
- **Nächster Schritt (laut Handover §2c-7 + Register):** Deployment-Entscheidung
  `final_infer.pt → vinylnet_base_best.pt` (klangwirksam ⇒ §4) + RX-12-Vergleich
  (DRT-16); ggf. Witness-Kanal.
- **Kostenklasse:** `menschlich` (Deployment + §4), dann `extern-RX` (DRT-16).

---

## 3. Denoise (Breitband)

- **Aktiver Produktionspfad:** DFN3 (DeepFilterNet) aktiv
  (`phase_03_denoise`); zusätzlich Psychoakustik-Budget
  (`audibility_budget.py`) teil-verdrahtet (Flag AUS, B3-abgelehnt).
- **Gemessener Stand (Register):** **M9/TF-GridNet-Pfad endgültig gescheitert**:
  - M9-Gate 2026-11-18 (V2-Kandidat, 2.000-Paar-Retrain):
    **`gate_bestanden=false, vorteile_rauscharm=0`** — Beleg
    `2026-11-18_m9_gate.md` (Never-worsen ✗ VERFEHLT, Rausch-Arm 0/3).
  - „300-Paar-Retrain“ nicht belegbar (nur 25 echte MUSDB-Paare ursprünglich,
    300 Paare erst seit 2026-11-17, D-K2-5-Muster).
- **Kandidaten:** Witness-Kopf mit `musik_mos`-Loss (DRT-8/10, Code integriert);
  TF-GridNet V1+V2 = **abgelehnt** (gescheitert).
- **Kandidaten-Befund:** TF-GridNet `gate_bestanden=false` (Beleg
  `2026-11-18_m9_gate.json`); Witness-`--lambda-mos`-Kopf noch ohne reines
  Denoise-Gate-Ergebnis — der Denoise-Weg ist gemäß §2c-1 ausdrücklich der
  „Witness-Kopf mit Wohlklang-Loss“ als **nächster Kandidat im GPU-Fenster**.
- **Nächster Schritt (laut Handover §2c-1 + Register):** Witness-Kopf mit
  `musik_mos`-Loss trainieren + Gate (`--mos`), DRT-8-Ganz-Titel, dann §4.
- **Kostenklasse:** `GPU-teuer` (Training + Gate), dann `menschlich` (§4).

---

## 4. Declip (Clipping)

- **Aktiver Produktionspfad:** `phase_07_declipper` (PCHIP-Bestand, formtreu)
  **plus** Musik-Declip-Kopf (A-SPADE-basiert) **verdrahtet aber Flag AUS**
  (`backend/core/dsp/…`, `use_witness_kopf_*/use_aspade_*`).
- **Gemessener Stand (Register):**
  - **k398-ΔSDR-Gate BESTANDEN 2026-11-17**: Träumer **+0,81 dB**, never-worse
    **3/3** — Beleg `2026-11-13_musik_declip_durchbruch.md` + `…gate_leakfrei.md`
    (Durchbruch: LOO leak-frei, Boogie −9,99 → +5,60 dB SDR, +15,6 dB;
    Träumer −13,72 → −5,30 dB, +8,4 dB; in-Domäne MUSDB −9,09 → +27,0 dB).
  - **n≥10-Sinn-Beweis verfehlt:** Batch 1 (2026-11-19) **1/10 besser,
    ΔMOS −0,001 — Kriterium (a) verfehlt**.
  - **DRT-8-Ganz-Titel verfehlt (2026-11-21):** nie-schlechter **NEIN**
    (`mos_min −0,474, defektlast_max +0,397` — Kriterium (b) verfehlt).
  - Legacy-A-SPADE-Guard korrigiert (2026-11-22): Kandidat muss Proxy gegen
    Eingang **UND** PCHIP-Amtsinhaber senken; Regressionstest bestanden, **kein**
    neuer Qualitätsnachweis.
  - **DRT-5-Q-Erstbeleg (2026-11-21):** **0/10 Regionen Q-bewertbar**.
- **Kandidaten:** (a) Musik-Declip-Kopf (D-K4-1-Nachfolger, gemessen mit
  erstem generalisierendem Gewinn); (b) A-SPADE domänen-konditioniert
  (FiLM/AdaLN, **eine** Datei statt 2–3 Modelle — Architektur-Entscheidung
  `2026-11-27_aspade_architekturentscheidung.md`, DRT-2-Zwei-Arm-Loss,
  Gate-Ziel im Loss). A-SPADE-v1 (MUSDB-Vocals-trainiert) ist auf Mixes mit
  **Q −0,63** gescheitert (= Domänen-Mismatch, kein Modell-Problem).
- **Kandidaten-Befund:** ΔSDR-Gate **bestanden** (+0,81 dB, 3/3 never-worse),
  aber Sinn-Beweis/DRT-8 **verfehlt** (1/10 bzw. nie-schlechter NEIN).
- **Nächster Schritt (laut Register):** Ursache der **0/10 Q-Bewertbarkeit**
  ermitteln und ≥6 bewertbare Schaden/Clean-Paare belegen; danach DRT-8 mit
  ≥10 Titeln gegen Bestands-Pipeline erneut bestehen, identischer-Paar-
  Kanalsatz-A/B und §4-Hör-Sign-off (`docs/guides/DECLIP_SIGNOFF_RUNBOOK.md`).
- **Kostenklasse:** `GPU-teuer` (DRT-8-Neumessung) + `menschlich` (§4),
  RX-Parität `extern-RX`.

---

## 5. Dehum (Netzbrummen)

- **Aktiver Produktionspfad:** Bestands-Phase aktiv (CRITICAL-Priorität).
- **Gemessener Stand (Register):**
  - **Sinn-Beweis verfehlt:** hum 0/3 besser, ΔMOS −0,026 (neutral;
    2026-11-18); n=10 (signal10b) **1/10 besser, ΔDefektlast −0,002,
    ΔMOS −0,029 — Kriterium (a) verfehlt**.
  - **Witness-Kanal hum Gate-bestanden 2026-11-23:** `q 1,0475, nw 1,0,
    mos +0,27 report-only` — Beleg `2026-11-23_witness_kopf_gate_hum.json`
    (§4-Paket erzeugt).
  - **Hör-Sitzung 2026-12-05 (D-K3-113):** hum **6/0 (p=0,0312)**, Kandidat A
    bevorzugt — **kein Flag-Flip**.
- **Kandidat:** Witness-Kopf hum (Gate-bestanden, Flag AUS).
- **Kandidaten-Befund:** Regionen-Gate **bestanden** (`q 1,0475, nw 1,0`);
  Sinn-Beweis **verfehlt** (1/10).
- **Nächster Schritt (Register):** DRT-8-Ganz-Titel (musik_mos/defektlast,
  n≥10) + Kanalsatz-A/B (DRT-12) + §4-Hör-Sign-off; Neumessung pegel-gematcht
  (28.11.-Urteile invalidiert).
- **Kostenklasse:** `menschlich` (§4/A/B), vorgelagert ggf. `GPU-teuer`
  (DRT-8).

---

## 6. Wow/Flutter

- **Aktiver Produktionspfad:** Bestands-Phase 12 (`phase_12_wow_flutter_fix`,
  CRITICAL 9).
- **Gemessener Stand (Register):**
  - **Sinn-Beweis verfehlt:** wowflutter 0/3 besser, ΔMOS −0,024 (neutral);
    n=10 (signal10b) **3/10 besser, ΔDefektlast −0,013, ΔMOS −0,008 —
    Kriterium (a) verfehlt**.
  - **Witness-Kanal wow Gate-bestanden 2026-11-23:** `q 1,0035, nw 1,0,
    mos +0,35 report-only` — Beleg `2026-11-23_witness_kopf_gate_wow.json`.
  - **WF4 (Warp-Head, M12):** B3-Ablehnung `M12-WF4` war **Mess-Artefakt**
    (D-K3-85: `wf4_warp_head.onnx` existierte nie ⇒ No-Op-Vergleich);
    Neumessung 2026-11-11 **ABGELEHNT auf Substanz**: pfad_wirksam ✓,
    never_worsen ✓, **1/6 Vorteile, p=0,21875** — Flag bleibt AUS
    (`docs/reports/current/b3_objektivbeschluss_M12-WF4.json`).
- **Kandidaten:** Witness-Kanal wow (Gate-bestanden); **WF4-Kopf**
  (`use_wf4_warp_head`, R1 trainiert: 50/50 Epochen, 316 s — als M12-Stufe
  B3-**abgelehnt**).
- **Kandidaten-Befund:** Witness wow **Gate-bestanden** (`q 1,0035`);
  WF4 **abgelehnt** (1/6, p=0,21875, nie-worsen ✓ aber nicht signifikant).
- **Nächster Schritt (Register):** DRT-8-Ganz-Titel (n≥10) + Kanalsatz-A/B
  (DRT-12) + §4-Hör-Sign-off; WF4-Kopf-Neubewertung bleibt Alternative.
- **Kostenklasse:** `menschlich` (§4), WF4-Alternative `GPU-teuer`.

---

## 7. HF-/Bandbreiten-Rekonstruktion

- **Aktiver Produktionspfad:** **DSP-SBR aktiv** (sicherer Produktionspfad);
  `use_bw_v5` bleibt **AUS** (kein Flag-Flip).
- **Gemessener Stand (Register):**
  - **FlashSR-Finetune verfehlt:** mean ΔSDR **−4,61 dB** (min −10,60 dB),
    Gate verfehlt — nicht im Signalpfad, kein Produktionsrisiko (D-K3-94,
    `2026-11-10_flashsr_d3_gate.md`; Robustheitslauf raw −9,04 dB).
  - **AERO + FlashSR verfehlen Never-worsen** (min ΔSDR < 0 auf allen 3
    MUSDB-Tracks) — `2026-10-06_bwe_candidates.json`: DSP-SBR-Baseline gewinnt
    Direktvergleich (20,08/20,19/… dB vs. 15,24/… bzw. 17,69/…).
  - **BW-V5-Retrain ursprünglich abgelehnt:** HF-Gain 51,0–85,8 linear
    (≈ +17 dB) physikalisch unplausibel (`2026-10-27_kp7_hf_gate.json`).
- **Kandidat:** BW-V5-Retrain mit gehärtetem Loss (HF-Gain-Cap + Natürlichkeits-
  Term) — `2026-12-02_bw_v5_loss_gate_haertung.md`.
- **Kandidaten-Befund (Gate BESTANDEN 2026-12-03, hart):**
  `2026-12-03_kp7_hf_gate.json`:
  - `gate_passed: true` mit **Untergrenze ≥ 1,02 UND referenzbasierter
    Plausibilitäts-Obergrenze** (Ceiling delta-basiert);
  - HF-Gain neu: **toene 17,1**, **breitband 4,4** linear (Ceiling 41,8 / 12,6
    — je `gain_vs_ceiling` 0,41 / 0,35 ⇒ *implausible=false*);
  - **Zeugen (report-only):** HNR-Delta **toene −3,7 dB**, **breitband
    −1,7 dB**; musik_mos `null` (nicht messbar). §4-Hör-Sign-off offen.
- **Nächster Schritt (Register):** §4-Hör-Sign-off (HNR-Zeugen toene −3,7 /
  breitband −1,7 dB) — `use_bw_v5` bleibt bis dahin AUS; oder (b) ist mit
  2026-10-06 als „kein Kandidaten-Gewinn im Zoo“ gemessen (Re-Training + Gate
  in GPU-Fenster).
- **Kostenklasse:** `menschlich` (§4-Hör-Sign-off; das Re-Training/Gate ist
  bereits gelaufen).

---

## 8. Stereo-Imaging/Azimuth

- **Aktiver Produktionspfad:** Bestands-Heuristik aktiv (Stereo-Invarianten),
  seit 3-Schicht-Fix 2026-11-18 (§III.15).
- **Gemessener Stand (Register):**
  - **Sinn-Beweis maschinell 3/3 (`balance_besser`):** ANiMAL −3,50→−0,15 dB,
    Alexander Ross +4,55→0,00 dB, **Snowmine −4,09→+0,00 dB** (2026-11-20,
    End-to-End nach Never-worsen-Arbiter-Notch-Fix — Beleg
    `2026-11-20_snowmine_stereo_fix_v2.json`).
  - **n≥10-Auswertung (2026-11-23, seed 43):** **8/10 besser, balance 8/10,
    ΔDefektlast −0,014, ΔMOS −0,010 (sub-JND), 0 Überrestaurationen —
    Kriterium (a) wegen ΔMOS knapp verfehlt**.
  - **UAT-R5-Befund (Real-Audio, reproduzierbar 2026-11-15 UND -23):**
    Vocals-Stereo-Korrelation Segment 0 **0,595 → 0,758 (MUST-FAIL)** — der
    konkrete Stereo-Qualitätsbefund, den diese Zeile schließen muss.
- **Kandidaten:** Bestands-Fix (kein separater ML-Kandidat benannt).
- **Kandidaten-Befund:** maschineller Balance-Sinn-Beweis 3/3; n≥10 knapp
  verfehlt (8/10 besser, aber ΔMOS −0,010 sub-JND).
- **Nächster Schritt (Register):** Hör-Vergleich (§4) + ggf. ΔMOS-Hebel/
  Titel-Erweiterung; danach GESICHERT-Nachweis.
- **Kostenklasse:** `menschlich` (§4).

---

## 9. Dereverb (Nachhall)

- **Aktiver Produktionspfad:** WPE-DSP aktiv; **SGMSE+-Musik abgelehnt**
  (K0-B NO-GO).
- **Gemessener Stand (Register):** **Status `GESICHERT`** (einzige Disziplin
  der 10 auf diesem Niveau).
  - **Sinn-Beweis-Rezept `raum` (Kriterium a) BESTANDEN: 6/10 besser,
    ΔDefektlast-Mittel −0,346, ΔMOS-Mittel +0,639, 0 Überrestaurationen** —
    Belege `2026-11-18_sinn_beweis_15_rezepte.md` +
    `data/schadens_proben_raum10/bewertung.json`.
- **Kandidaten:** WPE-DSP (der aktive, messbar beste); SGMSE+ = abgelehnt.
- **Kandidaten-Befund:** `raum` sinn-beweis-bestanden (6/10, ΔMOS +0,639).
- **Nächster Schritt (Register):** §4-Runbook
  (`docs/guides/GO_NO_GO_DECISION_PROTOCOL.md`); Hör-/RX-Vergleichstest als
  Bestätigung; danach Kandidat-Bewertung.
- **Kostenklasse:** `menschlich` (§4-Bestätigung), `extern-RX` für PARITAET.

---

## 10. Dropout-/Riss-Reparatur

- **Aktiver Produktionspfad:** Dropouts erkannt, **konservativ behandelt**
  (§V6 (copilot-instructions.md)).
- **Gemessener Stand (Register):**
  - **Sinn-Beweis verfehlt:** dropout 0/3 besser, ΔMOS −0,024 (neutral);
    n=10 (signal10c) **0/10 besser, ΔDefektlast +0,041, ΔMOS −0,024 —
    Kriterium (a) verfehlt**.
  - **Witness-Kanäle Gate-bestanden (2026-11-22/23):** `dropouts` q 0,71 /
    `dropout_oxide` q 0,81 / `tape_splice` q **2,0-Clip**, nw je 1,0, mos
    +1,35/+1,09/+1,49 — Belege `2026-11-22_witness_kopf_gate_dropouts.json`,
    `2026-11-23_witness_kopf_gate_{dropout_oxide,tape_splice_artifact}.json`.
  - **Spreu/Weizen-Trennung (2026-11-23):** dropout_head_contact (q 0,58) /
    dropout_oxide (q 0,81) / dropouts (q 0,71) / tape_splice (q 2,0-Clip) sind
    **SPREU** (unter den harten Durchbruch-Schwellen q_median ≥ 0,95, q_anteil
    ≥ 0,96) — `2026-11-23_spreu_weizen_trennung.json`.
- **Kandidaten:** Witness-Köpfe dropouts / dropout_oxide / tape_splice /
  dropout_head_contact (ANT-A-Feinjustierung nötig).
- **Kandidaten-Befund:** Regionen-Gate **bestanden** (nw 1,0), aber Q niedrig/
  geclippt (daten-arm: Witness hoAUC 0,79/0,76); Sinn-Beweis **verfehlt** (0/10).
- **Nächster Schritt (Register):** ANT-A-Feinjustierung (q < 0,95: dropouts/
  oxide; tape_splice q-Clip) + DRT-8-Ganz-Titel (n≥10) + §4-Hör-Sign-off.
  Parallel die **Dropout-Expansions-Kette** (Daten-Expansion, dann
  Detektor→Kopf→Gate) laut §3-Punkt 49.
- **Kostenklasse:** `GPU-teuer` (Expansions-Kette/Retrain), `menschlich` (§4).

---

## 11. Rangliste — 10 größte Wohlklang-Hebel (laut Beleglage)

Geordnet nach (belegter Wirkungs-/Hebel-Größe × Nähe zum Abschluss), jede
Position mit Begründung aus den Dokumenten.

| # | Hebel | Begründung (Belege) | Klasse |
|---|---|---|---|
| 1 | **Decrackle: VinylNet-Retrain deployen** | Größter *objektiv belegter* Einzelgewinn, Tor bereits offen: SI-SDR **+4,89 dB** (14,66→19,55), Clean-Schutz **−4,75 dB → −0,12 dB** repariert, Never-worsen auf allen 4 Schweregraden BESTANDEN, MERT 0,988→0,997. Nur noch §4-Deployment-Entscheidung + RX-Vergleich. (`2026-11-23_vinylnet_retrain_never_worsen.md`) | menschlich → extern-RX |
| 2 | **Dereverb: GESICHERT-Abschluss als Vorlage** | Bereits `GESICHERT` mit ΔMOS **+0,639**, ΔDefektlast **−0,346** (raum 6/10) — der einzige fertige interne Nachweis; belegt das Zielbild für alle anderen Disziplinen. (`2026-11-18_sinn_beweis_15_rezepte.md`) | menschlich |
| 3 | **Wohlklang-Ordnungs-Rollback-Kollaps beheben** | Priorität‑1 laut Handover: Basis-Verarbeitung seit 2026-11-18 **regressiert** (Reál rms 0,169 → 0,065 ≈ 9× kollabiert; Hörrunden „Schaden gewinnt 2/2“). Upstream-Forensik der §5b.4-Schwellen-Verdrahtung steht im Vordergrund — betrifft **jeden** Titel. (`2026-11-29`/`-30` SOTA_HANDOVER §2/§3) | autonom-CPU |
| 4 | **Denoise: Witness-Kopf mit musik_mos-Loss trainieren** | TF-GridNet V1+V2 endgültig gescheitert (`gate_bestanden=false`, 0/3 rauscharm); gespiegelter §2c-Register-Hebel „größter Register-Hebel nach Reihenfolge“; Denoise ist die breitbandigste, oft frequenteste Defektklasse. (`2026-11-18_m9_gate.md`, §2c-1) | GPU-teuer |
| 5 | **Declip: 0/10-Q-Bewertbarkeit klären + DRT-8 wiederholen** | Einziger ML-Kandidat mit echtem generalisierendem Gewinn (**+15,6 dB** SDR Boogie, +8,4/+6,9 dB), aber Sinn-Beweis (1/10) und DRT-8 (nie-schlechter NEIN, `−0,474`) blockieren die Aktivierung. (`2026-11-13_musik_declip_durchbruch.md`, Register) | GPU-teuer + menschlich |
| 6 | **HF/BW: BW-V5-retrain §4-Sign-off** | Gate nach Härtung **bestanden** (`2026-12-03_kp7_hf_gate.json`, `gate_passed: true`), HF-Gain toene 17,1/breitband 4,4 plausibel; nur noch Hör-Sign-off (HNR-Zeugen −3,7/−1,7 dB) fehlt zum Flag-Flip. | menschlich |
| 7 | **Declick: Kanalsatz-A/B wiederholen** | Witness-Kanal clicks Gate-bestanden (q 1,1478), aber 12-Kanal-Satz **verlor** den A/B (9/17/19) und Hör-Sign-off 28.11. invalidiert — der „0/12“-Gegenbeweis (Regel 6) ist die strukturelle Schlüssel-Schleuse für die ganze Witness-Familie. | menschlich |
| 8 | **Wow/Flutter: Witness-Kanal wow aktivieren** | Gate-bestanden (q 1,0035, nw 1,0, mos +0,35); WF4 ist als M12-Stufe B3-abgelehnt (1/6, p=0,21875), daher ist der Witness-Kanal der aussichtsreichste Pfad. | menschlich |
| 9 | **Dehum: Witness-Kanal hum aktivieren** | Ebenfalls Gate-bestanden (q 1,0475, nw 1,0) + Hör-Sitzung 6/0 (p=0,0312); fehlt nur DRT-8 + §4. Geringere Breiten-Wirkung als Denoise/Decrackle, daher unten. | menschlich |
| 10 | **Dropout-Expansions-Kette** | Family-Klassen daten-arm (hoAUC 0,76–0,79), alle Dropout-Köpfe SPREU (q 0,58–0,81, tape_splice q 2,0-Clip); Expansions-Kette + ANT-A-Feinjustierung ist der belegte Weg, aber langwierig und titel-selten. (`2026-11-23_spreu_weizen_trennung.json`) | GPU-teuer |

> **Nicht aufgenommen (bewusst):** Stereo-Imaging (Rang wäre hoch — 8/10 besser
> und ein realer UAT-MUST-FAIL `0,595→0,758` — aber der „nächste Schritt“ ist
> rein Hör-/Titel-Erweiterung ohne neuen Algorithmus-Kandidaten, daher als
> Lücke mit laufendem Schritt, nicht als algorit­hmischer „Hebel“ geführt).
> M5-vocos / BigVGAN-F3 / D3-Anhebungen (SR) sind durch B3-/Hörbeschlüsse
> belegte **NO-GOs** und stellen daher keine aktiven Hebel dar.

---

## 12. Quer-Sachstand (nicht disziplin-gebunden, aber betrifft alle Pfade)

- **Alle vier GPU-Ketten vollständig** (D3-/Kette-1…4), kein GPU-Job offen
  (§3-Punkt 48h der SOTA_HANDOVER) — Rechenfenster für Neumessungen/DRT-8 frei.
- **Metrik-Blindstellen (metrik-übergreifend):** `defektlast` nur 0,34-s-Fenster +
  Sättigungs-Blindheit (D-K3-95/97); `musik_mos` sieht Sättigung nicht — beide
  sind als Zeugen zertifiziert (Spearman 0,95), aber für Clipping/Sättigung
  blind (D-K3-95). Q≈0-Klassen sind metrik-blind (D-K3-95/97, §2-Punkt 25).
- **Witness-Kopf als tragende Infrastruktur:** 11 „Weizen“-Kanäle (clicks,
  compression_artifacts, dynamic_compression_excess, groove_echo, hum,
  phase_rotation, sibilance, sticky_shed_residue, tape_head_clog, wow,
  transport_bump) vs. 6 „Spreu“ — `2026-11-23_spreu_weizen_trennung.json`.
- **§4-Batch bleibt menschlich (Regel 6):** erst der gewonnene Kanalsatz-A/B
  darf in den §4-Batch — das „0/12“-Muster ist der strukturelle Gegenbeweis
  (WETTBEWERBS_PARITAET Regel 6).

---

## Anhang A — Quellenverzeichnis (gelesene Belege je Disziplin)

- `.github/WETTBEWERBS_PARITAET.md` (Disziplin-Tabelle, Regeln 1–9, RX-12-Vertrag, B3-Messung 2026-12-05) — *vollständig*.
- `docs/SOTA_HANDOVER.md` (1966 Z., §§0–7, alle „Update“-Blöcke 2026-11-06 … 2026-12-12) — *vollständig*.
- Declip: `2026-11-13_musik_declip_durchbruch.md`, `2026-11-27_aspade_architekturentscheidung.md`, `2026-11-27_dk4_1_kandidaten_evaluierung.md` (Register-Verweis), `2026-11-21_witness_q_erstbelege_clipping.json`.
- Decrackle: `2026-11-23_vinylnet_retrain_never_worsen.md`, `2026-10-12_vinylnet_decrackle.md`, `2026-11-17_kp6_noise_bank_vinyl_materialkorrektur.md`.
- Denoise: `2026-11-18_m9_gate.md` / `.json`, `2026-11-15_m9_gate.md`, `2026-11-06_ketten_verdrahtung_m9_m14.md`.
- HF/BW: `2026-12-02_bw_v5_loss_gate_haertung.md`, `2026-12-03_kp7_hf_gate.json`, `2026-10-27_kp7_hf_gate_v2.json`, `2026-10-06_bwe_candidates.json`, `2026-11-10_flashsr_d3_gate.md`.
- Wow/Flutter: `2026-11-23_witness_kopf_gate_wow.json`, `b3_objektivbeschluss_M12-WF4.json`, `2026-11-09_m12_pfad_erreichbarkeit.md`.
- Stereo: `2026-11-20_snowmine_stereo_fix_v2.json`, `2026-11-23_uat_freshness_d_k3_13.md`.
- Dereverb: `2026-11-18_sinn_beweis_15_rezepte.md` + `…_15_rezepte_bewertung.json`.
- Dropout: `2026-11-22_witness_kopf_gate_dropouts.json`, `2026-11-23_witness_kopf_gate_{dropout_oxide,tape_splice_artifact}.json`, `2026-11-23_spreu_weizen_trennung.json`.
- Querschnitt: `2026-12-10_sota_restaurations_prinzipien.md`, `2026-12-05_verzerrung_never_worse_gate.md`, `2026-12-11_eingriffs_senkungs_plan.md`.

---
*Bericht erstellt im Rahmen eines read-only-Research-Auftrags; keine Dateien
außer diesem Bericht geändert, kein Mess-Watchdog/Pipeline-Lauf gestört.*
