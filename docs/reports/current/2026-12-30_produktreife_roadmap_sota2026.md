# Produktreife-Roadmap SOTA 2026 — Fahrplan zur maximalen Produktreife

**Datum:** 2026-12-30 · **Grundlage:** `docs/SOTA_HANDOVER.md` §2 (priorisierte
Rest-Lücken), `.github/WETTBEWERBS_PARITAET.md`, `scripts/sota_deficit_gate.py
--abschluss --json` (43 offene Defizite), `docs/reports/current/2026-12-20_studio2026_ablations_plan.md`.

**Leitlinie (unumkehrbar):** Schadensfreiheit → Hörbarkeits-Reduktion →
Ordnungs-Konformität → Wohlklang-Steigerung (§G14/§G15). „Maximum" = Maximum
INNERHALB der harten Leitplanken (§G5 Determinismus, Never-worsen-Boden,
Hörordnung Ebene 1–3). **Kein Flag-Flip ohne §4-Hör-Gate** (§V7).

---

## 1. Wirkungs-Kette zur Produktreife (in dieser Reihenfolge)

Produktreife entsteht nicht durch Einzelmaßnahmen, sondern durch die Kette
**Daten → Köpfe/Modelle → Messung → Hör-Abnahme → Deploy**. Jede Stufe ohne
die Vorgängerstufe ist Wirkungs-Verlust (§G15 Wurzel vor Symptom).

| Stufe | Wirkung | Aktueller Stand | Nächster Schritt |
|---|---|---|---|
| **1. Trainingsdaten (Regionen/Titel je Klasse)** | Ohne ≥ 2 Titel/Klasse blockiert der Holdout-Leak-Schutz das Training (keine Trainingsregionen) | bandwidth_loss **1482** (voll), vocal_harshness **17**, crackle **391 = 1 Titel** | Expansionen crackle + vocal_harshness → Paare → ans Haupt-Manifest (läuft 2026-12-30) |
| **2. Witness-Köpfe / Detektoren** | Bestimmen, WO restauriert wird (Regionen-Wahrheit) | Kette-3: 8/20 trainiert, 12/20 CUDA-OOM (OOM-Fix `_eval_chunked` committet); Treue-Gates report-only unbestanden | Kette-3b nach Daten-Lücken erneut: 12 OOM-Klassen + crackle/vocal_harshness-Bestückung |
| **3. Ablations-/Wirkungsmessung** | Belegt, WELCHE Phase welchen Wohlklang-Beitrag leistet (statt Hoffnung) | Studio-2026-Treiber `scripts/ablate_studio2026.py` fertig (R0/A0–A6), Beleg **0 bytes** = Messung offen | Ablation auf n ≥ 6 unbekannten Titeln ausführen (D-K3-110) |
| **4. Hör-Abnahme (§4)** | Mensch entscheidet, nie der Agent (§9-Liste) | Declick A/B verloren (Lautheits-Konfundierung), Decrackle-Hörtest offen | pegel-gematchte 1-s-Proben erzeugen → User-§4-Sign-off |
| **5. Deploy / Flag-Flip** | Produktivwirkung | Nur Dereverb GESICHERT (WPE-DSP, ΔMOS +0.639) | erst nach §4-Gewinn je Disziplin |

## 2. Sofort umgesetzt (diese Session)

1. **Detektor-Datenlücken geschlossen (Stufe 1):** crackle-Expansion
   (`data/klassen_paare_expand_src`) und vocal_harshness-Expansion
   (`data/vocal_harshness_expand_src`) → `erstelle_klassen_paare.py` →
   `haenge_klassen_manifest_an.py` (dedupliziert, idempotent, report-only).
   Ziel: crackle ≥ 2 Titel (Holdout-Leak-Schutz entblockt), vocal_harshness
   ≥ 4 Titel.
2. **Gate-/Werkzeug-Reife:** R01/Silent-Loss/JSON-Interface (cli), V01/V02
   (batch), V05-Skip (linter), N13-Timeout-Marker, Vendor-Ausschluss
   (`aurik-auto-fix`) — 6 Commits, alle Pre-Commit-Gates grün.

## 3. Kurzfristig (nächste Sessions, Blocker-frei)

| # | Maßnahme | Wirkung | Blocker-frei? |
|---|---|---|---|
| 3.1 | **Studio-2026-Ablation (D-K3-110)** — `scripts/ablate_studio2026.py` auf n ≥ 6 unbekannten Titeln, Beleg `2026-12-26_studio2026_ablations_erstbeleg.jsonl` füllen | Belegt den klanglichen Boost der 3 STUDIO_ONLY-Phasen (vierte Säule) | ja (CPU-Messung, kein Flag-Flip) |
| 3.2 | **Kette-3b abschließen** — 12 OOM-Klassen + Treue-Gates je Klasse (report-only) | Witness-Köpfe für die Q≈0-Klassen | ja (GPU-Training, sequentiell) |
| 3.3 | **Fehlende Detektoren bestücken** — crackle (Expansion), vocal_harshness (Expansion), bandwidth_loss (voll) | Entblockt die Kopf-Neutrainings | ja (Daten, läuft) |
| 3.4 | **pegel-gematchte 1-s-Proben (Declick)** erzeugen | Voraussetzung für die A/B-Neumessung (Regel 6) | ja (Mess-Vorbereitung) |

## 4. Mittelfristig (braucht §4-Hör-Instanz = User)

| # | Maßnahme | Warum nicht autonom |
|---|---|---|
| 4.1 | Declick A/B-Wiederholung (Kanal-Satz) → §4-Sign-off | Hör-Entscheidung (§9-Liste) |
| 4.2 | Decrackle-Deployment `final_infer.pt` → `vinylnet_base_best.pt` | klangwirksam ⇒ §4 |
| 4.3 | Declip-Hörblock v2 → §4-A/B (bereit) | Flag `use_aspade_declipper` bleibt AUS bis Sign-off |
| 4.4 | DRT-16 / UTMOS-F8 Flag-Flip (r_finetune 0.1365 < 0.15) | §V7: kein stiller Flip |

## 5. Wettbewerbsparität — Lücken und Schritt-Pflicht

Nur **Dereverb = GESICHERT**. Die LUECKE-Disziplinen brauchen je einen
gemessenen Schritt (Regel 3) + §4-Gewinn (Regel 6), bevor sie `GESICHERT`
werden: **Declick** (A/B-Neumessung pegel-gematcht), **Decrackle**
(Hörtest echte Platten), **Denoise** (M9-Gate), **Declip** (Hörblock v2),
**Dehum, Wow/Flutter, HF-Rekonstruktion, Stereo-Imaging, Dropout,
Bedienung/Echtzeit** (Rezept/Messweg gemäß Tabelle). Keine Zeile trägt
`PARITAET` — dies ist kein Release-Gate, sondern die Evidenz-Pflicht.

## 6. Leitplanken (verletzen = Abbruch)

- §G5 Determinismus: gleicher Input + Version ⇒ bit-identischer Output
- Never-worsen-Boden: kein klangliches Schlechterwerden gegenüber dem Input
- Hörordnung Ebene 1–3: keine Entscheidung gegen Ebene 1
- §V7: kein stiller Flag-Flip; §4-Hör-Gate vor jedem klangwirksamen Flip
- Trainings sequentiell (Job-Locks), GPU nie parallel zur Hörpaar-Erzeugung
- Keine Funktion ohne adäquaten Ersatz entfernen (User-Vorgabe 2026-10-28)

## 7. Fortschritts-Log

| Datum | Fortschritt | Beleg |
|---|---|---|
| 2026-12-30 | 6 Commits (Gate-Reife), Detektor-Datenlücken crackle/vocal_harshness in Überführung, Roadmap dokumentiert | `git log 48ce374d…805d6b6d`, dieses Dokument |
