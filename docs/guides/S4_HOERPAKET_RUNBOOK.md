# §4-Hörpaket-Runbook — alle offenen Hör-Gates (Stufe 6, Stand 2026-12-26)

> **Zweck:** Jedes noch offene §4-Hör-Gate (Witness-Klassen, Tier-1-Schalter,
> Declipper, W4-Flags) hat hier ein fertiges Rezept: was rendern, wie
> pegel-gematcht, was hören, wie entscheiden. Hör-Instanz = Michael Arnold
> (Hörordnung `.github/instructions/hoerordnung.instructions.md`; Verfahren
> `docs/guides/GO_NO_GO_DECISION_PROTOCOL.md`, beratend).
>
> **Lehren aus D-K3-151/154:** Hörpaare MÜSSEN pegel-gematcht sein
> (RMS-angleich auf das Original, Peak-Decke ≤ 0,99 — lineare Skalierung,
> kein Hard-Clip); „zu heiße“ Paare und zeitversetzte Witness-Schnitte sind
> unbrauchbar. Jedes Paket wird deshalb mit dem bestehenden Render-Werkzeug
> erzeugt und VOR der Sitzung maschinell gegengeprüft (Peak/RMS-Delta).

## 0. Einmalige Vorbereitung je Sitzung

```bash
cd /media/michael/Software\ 4TB/Aurik_Standalone

# 1) Hörproben für eine Witness-Klasse rendern (A=defekt, B=restauriert,
#    deterministisch, seed-fix, pegel-gematcht):
.venv_aurik/bin/python scripts/erstelle_witness_kopf_hoerproben.py \
  --klassen <witness> --paare 6 --seed 42

# 2) Maschinelle Vorab-Prüfung (Lehre D-K3-151):
.venv_aurik/bin/python scripts/verify_witness_kopf_gate.py --klasse <witness> 2>&1 | tail -5
#    Peak muss ≤ 0,99 sein, RMS-Delta < 0,5 dB — sonst Paket verwerfen und neu rendern.
```

## 1. Witness-Klassen (16) — je Klasse: Flag `aus_witness_kopf`, Gate-Beleg

| # | Witness (Flag) | Was hören (A→B) | Gate-Beleg (neueste) |
|---|---|---|---|
| 1 | clicks | Klicker deutlich weniger, Musik/Zischlaute unverändert | `*_witness_kopf_gate_clicks.json` |
| 2 | compression_artifacts | Pumpen/Atmen weg, kein Dynamikverlust | `*_gate_compression_artifacts.json` |
| 3 | dynamic_compression_excess | natürliche Makrodynamik zurück, kein Über-Eingriff | `*_gate_dynamic_compression_excess.json` |
| 4 | groove_echo | Echo/Groove-Artefakt weg, Rhythmus intakt | `*_gate_groove_echo.json` |
| 5 | hum | Brumm weg, Grundton/Sub intakt | `*_gate_hum.json` |
| 6 | jitter_artifacts | Zittern weg, keine Schwammigkeit | `*_gate_jitter_artifacts.json` |
| 7 | phase_rotation | Mono-Kompatibilität/Stabilität besser, Stereo-Breite erhalten | `*_gate_phase_rotation.json` |
| 8 | sibilance | Schärfe weg, kein dumpfer Gesang | `*_gate_sibilance.json` |
| 9 | sticky_shed_residue | Schmiere weg, kein Detailverlust | `*_gate_sticky_shed_residue.json` |
| 10 | tape_head_clog | Dumpfheit weg, Brillanz natürlich | `*_gate_tape_head_clog.json` |
| 11 | tape_head_level_dip | Pegel-Dip behoben, kein Pumpen | `*_gate_tape_head_level_dip.json` |
| 12 | transport_bump | Stoß weg, kein Timing-Versatz | `*_gate_transport_bump.json` |
| 13 | wow | Tonhöhen-Schwanken weg, Vibrato natürlich | `*_gate_wow.json` |
| 14 | dropout_head_contact | Aussetzer geschlossen, keine Artefakte | `*_gate_dropout_head_contact.json` |
| 15 | dropouts | Aussetzer geschlossen, keine Dopplungen | `*_gate_dropouts.json` |
| 16 | dropout_oxide | Oxid-Dropouts weg, Rauschen natürlich | `*_gate_dropout_oxide.json` |
| 17 | tape_splice_artifact | Klebestellen weg, keine Sprünge | `*_gate_tape_splice_artifact.json` |

**Sitzungsablauf je Klasse** (ohr_panel, verblindet):
1. 6 A/B-Trials blind hören (`l/r/=`, Enter = nochmal).
2. Entscheidung je Trial: B besser / gleich / schlechter.
3. **GO nur** bei ≥ 5/6 „B besser oder gleich“ UND 0 „B deutlich schlechter“
   (Hörordnung Ebene 1–3: Schadensfreiheit zuerst).
4. Verdikt + n im Gate-Beleg nachtragen (Skript `scripts/ohr_kalibrieren.py` bzw.
   `verify_witness_kopf_gate.py --hoerbeleg`), Flag-Flip erst nach GO.

## 2. Tier-1-Schalter (D-K4-19) — `use_clean_region_freeze`

- Render: `erstelle_witness_kopf_hoerproben.py --klassen clean_region_freeze`
  (A=Bestand, B=Freeze ein).
- Hören: außerhalb der Defektregionen MUSS B == A klingen (R-1 Minimal-Eingriff);
  in den Regionen darf B nicht schlechter sein.
- **GO nur**, wenn B außerhalb bit-/hör-identisch und in keiner Region schlechter;
  danach gepaarte DRT-8-Messung als Zweitbeleg (§4-Verfahren).

## 3. Declipper (D-K4-1) — eigenes Runbook

- Siehe `docs/guides/DECLIP_SIGNOFF_RUNBOOK.md` (PCHIP/A-SPADE, DRT-8 n≥10,
  never-worsen auf Original). Dieses Paket NICHT mit den Witness-Sitzungen mischen.

## 4. W4-Flags (phase14-Korrelations-Deckel, ANT-A-Guard)

- Render: A=Bestand, B=Flag ein (je Flag eigene Sitzung, nicht vermischen).
- Hören: (a) phase14-Deckel: Stereo-Breite/Balance — B darf nicht enger klingen,
  nur stabiler; (b) ANT-A-Guard: kein hörbarer Eingriff am Naturklang.
- **GO nur** bei „nicht schlechter“ in allen 6 Trials; sonst Flag AUS lassen
  (Default bleibt AUS — bit-identisches Bestandsverhalten).

## 5. Nachbereitung jeder Sitzung

1. Verdikt-Datei (`docs/reports/current/<datum>_s4_verdict_<klasse>.json`) mit
   n, Verteilung, Freigabe GO/NO-GO, Datum — committen (Gate-Beleg).
2. Flag-Flip NUR nach GO und nur über `music_model_flags.py` (kein Hand-Edit
   an Flags im Code — `aurik-flag-wirkungs-gate` prüft die Wirkung).
3. Register-Zeile der Klasse auf GESICHERT setzen (mit Verdikt-Beleg als
   Referenz) — erst danach zählt die Paritäts-/Wettbewerbs-Zeile.

> **Statusübersicht (2026-12-26):** alle 16 Witness-Flags + D-K4-19 + D-K4-1 +
> W4-Flags warten auf §4. Maschinelle Gate-Belege existieren für alle 16
> Witness-Klassen (neueste 2026-12-25); es fehlt ausschließlich die menschliche
> Abnahme nach diesem Runbook.
