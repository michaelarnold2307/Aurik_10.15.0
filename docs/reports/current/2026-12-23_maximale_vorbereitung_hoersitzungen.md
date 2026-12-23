# Maximal-Vorbereitung: Hör-Sitzungen & Folge-Messungen (Stand 2026-12-23)

**Zweck:** Alles, was ohne Render-/GPU-Eingriff vorbereitbar ist, liegt hier als
geprüfter, ein-Befehl-fähiger Plan. Jede Sitzung wurde maschinell trocken
gebaut (`hoersitzung.py bauen`) — „bereit" heißt: baut sauber mit n ≥ 6 je Block.
Reihenfolge = Zielformel-Priorität (Schadensfreiheit → Hörbarkeit → Ordnung →
Wohlklang); Hörordnung: die menschliche Instanz entscheidet, Metriken sind Zeugen.

## 1. SOFORT hörbar

### 1.1 Declip §4-A/B (D-K4-1) — erster und wichtigster Block

- **Paket:** `study_stimuli/hoerproben/declip_gebunden_v2/` — render-gebunden,
  12 Paare (declip 6 + gegenprobe 6), je Paar render.json-Beleg.
- **Trockenbau 2026-12-23 verifiziert:** 18 Proben (12 Paare + 6 Kontrollen),
  9 Runden, ≈ 133 Minuten Hörzeit; Blöcke declip=6, declip_gegenprobe=6.
- **Befehl:**
  `.venv_aurik/bin/python -B scripts/hoersitzung.py los --proben study_stimuli/hoerproben/declip_gebunden_v2 --hoerer michael`
- **Auswertung:** `scripts/hoersitzung.py auswerten --proben study_stimuli/hoerproben/declip_gebunden_v2`
  → `aurik.ab_stats/2` + render-gebundener `aurik.hoerbeleg/1`.
- **Entscheidungs-Regel:** n=6 ⇒ kleinstmögliches p = 0,03125 (6/6).
  `use_aspade_declipper` wird **nur** nach signifikantem Verdikt geflippt
  (`flag_freigabe.py` fail-closed); die Gegenprobe dient als Ehrlichkeits-Kontrolle
  (fremdes Material, kein Modus-Flip ohne Verdikt).

### 1.2 W-Sitzungen (W-1/W-4/W-5) — Pakete im ALT-Format, Neu-Packen nötig

- **Befund 2026-12-23 (Trockenbau):** `wo_ordnung_5b4_aktuell` und
  `wo_ordnung_5b4_hist_vs_aktuell` bauen **keine** Sitzung („alle Pakete fehlen,
  sind zu klein (n < 6) oder unlesbar") — die 11-05-Pakete liegen im alten
  ohr_panel-/ab_harness-Format, nicht im render-gebundenen hoersitzung-Format.
- **Konsequenz:** W-1/W-4/W-5 brauchen nach SWEEP_ENDE ein Neu-Packen über
  `erstelle_hoerproben.py` (render-gebunden, §V8-Song-Isolation) — die
  Hör-Entscheidungen W-1 (widersprüchliche Objektiv-Belege, Hörordnung §7) bleiben
  menschlich offen. Keine Umetikettierung der Alt-Pakete (Register-Handover-Regel).

## 2. Nach SWEEP_ENDE (Render-Sperre: keine Hörpaar-Erzeugung parallel zu Sweep/GPU)

### 2.1 UTMOS-F8 §4-Hör-Gate (D-K4-4)

- **Messlage:** r_finetune 0,1365 (< 0,15 knapp verfehlt), Vorsprung +0,2406
  vs. Sprach-Original ⇒ Entscheidung bei der Hör-Instanz.
- **Render (CPU, erst nach SWEEP_ENDE):** die 3 Vertrags-Referenz-Songs
  (B3-Korpus, vgl. W-2/W-3-Sitzungen) je zweimal: F8-Flag AUS und AN
  (`use_utmos_music`, Default AUS). Pfade beim Render verifizieren.
- **Sitzung:** analog 1.1; Kriterium aus D-K4-4: „keine Rollback-Änderung ohne
  Hör-Verbesserung". Kein Flip ohne Verdikt.

### 2.2 B3-Nachmessungen (GPU-Fenster, nach Kette-3)

- `python3 -B scripts/b3_stufenmessung.py --stages M12-WF4,M12-TPV2,M5-vocos`
- Vor jeder Messung: Pfad-Gate/Modell-Zeuge (Lehre D-K3-85/90: Mess-Artefakte
  statt Qualitätsurteile vermeiden).

## 3. Nach KETTE3-ENDE (Witness-Neutrainings, D-K3-183)

1. **Treue-Arm auswerten und buchen:** `verify_witness_kopf_gate.py --treue`
   je Klasse (report-only) — Treue wird Aktivierungs-Voraussetzung für Hörpakete.
2. **Hörpakete neu bauen** je treuer Klasse:
   `erstelle_witness_kopf_hoerproben.py --klassen <K> --paare 6`
   (A = Schaden, B = Kopf-Ergebnis). Alt-Befund: 8 Klassen erreichten keine
   6 Paare (Energie-Guard/fehlender Detektor) — nach Neutraining erneut prüfen.

## 4. Nach KETTE4-ENDE (Studio-2026, D-K3-110)

1. Erstbeleg buchen (`2026-12-XX_studio2026_ablations_erstbeleg.jsonl`):
   Matrix R0/A0–A6; Erfolgskriterium: positive Goal-Deltas ≥ 1 Dimension UND
   0 Verletzungen/0 Rollbacks — sonst begründet entfernt lassen.
2. **§4-A/B** (nach Erstbeleg): R0 vs. A0 sowie A0 vs. A1…A3, n ≥ 6,
   LUFS-pegelgleich, render-gebunden. Kein Modus-Flip ohne Verdikt.

## 5. Querschnitt (Dauer-Infrastruktur, nach Sweep)

- **Performance-Budget-Messung** (Spec 07 §9): deterministische RT-Messungen
  je qualifiziertem Pfad — reproduzierbare Laufzeitversprechen.
- **Hörbarkeits-Verdrahtung** (D-K3-186): `declick_core._log_repair_objective`
  als einziger Produktionsverbraucher ehrlich auf die bandweise/ATH-korrigierte
  Instanz stellen (Mess-Korrekturen D-K3-184/185 sind committed).

**Erledigt-Vermerk:** Sitzung 1.1 (Declip v2) ist der einzige sofort hörbare
Block; alles Weitere hängt an SWEEP_ENDE (Render-Sperre) bzw. KETTE3/4-ENDE.

## 6. Konkrete Befehle (geprüft 2026-12-23, Stand der Skripte)

- **B3-Nachmessung (nach Kette-3, GPU-Fenster):**
  `.venv_aurik/bin/python -B scripts/b3_stufenmessung.py --stages M12-WF4,M12-TPV2,M5-vocos --clips 3 --windows 2 --seconds 2.5 --seed 42`
  (Default-Stages des Skripts sind W-1/W-4/W-5/W-6/W-7; Quell-Korpus beim Lauf verifizieren.)
- **W-Pakete + UTMOS-F8-§4-Render:** beide brauchen einen **Flag-Paar-Modus**
  (Stufe an/aus je Titel) — `erstelle_hoerproben.py` hat keinen W-Stufen-/F8-Eintrag
  (geprüft: keine wo_ordnung/hf_gain-Referenzen). Offener Vorbereitungs-Punkt nach
  SWEEP_ENDE: Flag-Paar-Modus analog `--gebunden declip` ergänzen oder den
  b3_stufenmessung-Hörpfad nutzen; keine Umetikettierung der Alt-Pakete.
- **RT-Budget-Messung (Spec 07 §9):** kein eigenständiges Skript vorhanden —
  Messung über `performance_guard.py`-Harness nach Sweep aufsetzen.
