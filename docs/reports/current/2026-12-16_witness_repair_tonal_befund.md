# Witness-Reparatur: Hörer-Befund „Rechtecksignal" — Ursache und Korrektur — 2026-12-16

**Auslöser:** Hörer-Bericht der Sitzung `sitzung_witness_heil` (b50c8cd3280c):
„oftmals Rechtecksignal gehört … die Probe hat klanglich jedesmal überzeugt,
wurde jedoch durch das Rechtecksignal zunichte gemacht" — auf Nachfrage:
„zweite Hälfte", System-Lautstärke ~50–80 %.

## Korrektur der ersten Fassung (dieselbe Datei, früher am Tag)

Die erste Fassung dieses Berichts ist in drei Punkten **falsch** und wird
hiermit ersetzt (§V6 (copilot-instructions.md) — kein stilles Überschreiben):

1. **Hälften-Zuordnung falsch.** Die Fassung setzte „zweite Hälfte =
   Reparatur". Die Reihenfolge Bestand/Kandidat ist je Versuch randomisiert
   (`hoersitzung._schreibe_wav`, Feld `erstes` im versiegelten Schlüssel). Die
   seitenrichtige Auswertung (Quelldatei A vs. B statt Hälfte 1 vs. 2) ergibt
   für die „HF-Ton"-Versuche 8× erste und 4× zweite Hälfte — die Hälften-Angabe
   erklärt den Befund nicht.
2. **Ganzfenster-Delta = Skalenartefakt.** Der Gegenprobe-Erzeuger normierte A
   und B **getrennt** auf RMS 0,15 (`_pegel_match`). Die als „Ton/Periodik"
   gedeutete Differenz außerhalb des Reparaturfensters war skalierte Musik,
   kein Signalunterschied.
3. **„Schmalbandiger Ton als Hauptursache" nicht haltbar.** Siehe unten.

## Gemessene Ursache: lokale Pegel-Löcher in der Reparatur-Seite

Im 1-s-Reparaturfenster lag die Kandidat-Seite B lokal (0,25-s-Fenster,
Median der 10-ms-Frames) weit unter dem Schaden A, mit nur 10 ms
Linear-Crossfade — eine rechteckige Pegel-Hüllkurve, also ein
Musik-Aussetzer. Der regionsweite RMS-Guard `energie_plausibel` (Faktor 0,5)
ließ diese **lokalen** Löcher durch, weil die Regionsenergie insgesamt
plausibel blieb. Gesundheits-Prüfung mit Pegel-Loch-Arm
(`scripts/pruefe_stimuli_gesundheit.py --sitzung`, Schema
`aurik.stimuli_gesundheit/2`, Grenze −6,02 dB = 20·log10 0,5) über die
tatsächlich gespielten Cache-Dateien — Beleg
`docs/reports/current/2026-12-16_stimuli_gesundheit_witness_heil_v2.json`:

| Block | Versuche mit Loch | tiefstes Loch |
|---|---|---|
| compression_artifacts_gegenprobe | 6/6 | −35,3 … −30,5 dB |
| dropout_head_contact_gegenprobe | 6/6 | −21,7 … −20,5 dB |
| hum_gegenprobe | 6/6 | −18,6 … −17,5 dB |
| sibilance_gegenprobe | 6/6 | −22,4 … −21,0 dB |
| sticky_shed_residue_gegenprobe | 6/6 | −41,0 … −36,2 dB |
| tape_head_clog_gegenprobe | 6/6 | −36,6 … −35,7 dB |
| wow_gegenprobe | 6/6 | −21,1 … −20,0 dB |
| wow (Elke-Korpus, Render 16.12.) | 4/6 | −11,8 … −7,9 dB |

Summe: **46 von 108 Witness-Versuchen**; die übrigen 11 Blöcke (vinylnet,
clicks, dropouts, dropouts_gegenprobe, groove_echo, hum, jitter_artifacts,
phase_rotation, tape_head_level_dip, tape_head_level_dip_gegenprobe,
transport_bump) sind lochfrei. Die Gegenprobe-Stimuli stammen vom 09.12.,
also von **vor** dem Energie-Guard (Commit 4ed2bbc1, 14.12.); der wow-Fall
zeigt, dass auch der Regions-Guard allein nicht reicht.

## Nebenbefund: Architektur-Linien der WitnessKopf (nicht Hauptursache)

Die Rohausgabe aller 17 Kopf-Checkpoints trägt tonale Linien bei k·sr/16 und
einen negativen Gleichanteil. Ursache: vier ConvTranspose1d-Stufen (k 9,
Stride 4 — Schachbrett-Muster, Odena et al. 2016) und LeakyReLU(0,2) auch in
der letzten Schicht (`scripts/train_witness_kopf.py`, `WitnessKopf`).
Hörbarkeit (`residual_audibility`, Linie per ±40-Hz-Bandpass isoliert,
Kontext = A): k = 4 fast immer maskiert, k = 5 grenzwertig (wow,
phase_rotation, hum_gegenprobe), k = 6 (16,5 kHz, −45 … −62 dBFS) liegt unter
der Ruhehörschwelle (Terhardt, Vollaussteuerung ≙ 100 dB SPL angenommen).
Das Maskierungsmodell `masking_model.compute_masking_threshold_db` enthält
keinen ATH-Term und meldet solche Linien daher als „hörbar" — eine
Modellgrenze, keine Hörbarkeit. Die Linien sind ein messbares, behebbares
Architektur-Artefakt (D-K3-183, Retrain GPU-gebunden), aber **nicht** die
Erklärung des „Rechteck"-Eindrucks. Die Linien sind in fast allen
Witness-Blöcken auf der Kandidat-Seite nachweisbar; als **dominante**
HF-Töne (11 025 Hz = sr/4, 19 293,8 Hz = 7·sr/16) traten sie aber nur in
Loch-Blöcken der Gegenprobe auf (compression_artifacts, sticky_shed_residue,
dropout_head_contact) — dort fehlt die maskierende Musik, und die Linien
liegen frei.

## Korrektur (maschinell, 2026-12-16)

1. **Lokaler Pegel-Loch-Guard an der Quelle:** `witness_detektor.py`
   (`lokale_pegel_db`, `tiefstes_pegel_loch_db`, `energie_plausibel(..., sr=)`)
   — eine Quelle, aufgerufen von allen 17 `witness_kopf_*.py`; ein Kopf-Output
   mit lokalem Loch unter −6,02 dB wird verworfen (Rückgabe `None` ⇒
   bit-identischer Durchlauf). Die Witness-Kanäle sind Flag-AUS; der Guard
   ist reiner Schutz, kein Flip.
2. **Gesundheits-Gate:** Pegel-Loch-Arm in `pruefe_stimuli_gesundheit.py`
   (Schema /2, Exit 3) und fail-closed-Sperre in `hoersitzung._pruefe_paar`
   für `witness_*`-Blöcke (Dereverb-Blöcke erreichen legitim bis −6,6 dB und
   bleiben report-only).
3. **Erzeuger:** `erstelle_witness_kopf_hoerproben.py` und
   `erstelle_gegenprobe_hoerpaare.py` (Schema /2) — EIN gemeinsamer Gain für
   A und B (Peak-Deckel über beide Seiten), Checkpoint-SHA-256 je Klasse in
   Manifest und Beleg, Bereinigung verwaister Proben-WAVs.
4. **Trockenlauf-Beleg** (Neu-Render in ein ignoriertes Probe-Verzeichnis):
   wow 6 Paare, tiefstes Loch −5,8 … −0,6 dB (vorher 4/6 bei −7,9 … −11,8);
   dynamic_compression_excess 0 Paare (Guard verwirft); Gegenprobe wow 2 und
   hum 2 Paare (−3,2 … 0,0 dB), alle übrigen Gegenprobe-Kanäle 0 Paare
   (vorher Löcher −18 … −41 dB). Alle erzeugten Proben gesund (Exit 0).

## Einordnung für §4 (§8d Hörordnung)

Die Urteile der 8 Loch-Blöcke der Sitzung b50c8cd3280c sind als
Qualitätsurteil über die Köpfe **ungültig** (§8d Ziffer 3: ungesundes Paket);
die Produktion erzeugt diese Reparaturen nach dem Guard nicht mehr. Die
No-Flip-Lage ändert sich dadurch nicht (alle Witness-Kanäle bleiben Flag-AUS,
kein Flip ohne gültige Hör-Belege). Die 11 lochfreien Blöcke bleiben als
gesunde Bestand-Urteile gültig. Für die betroffenen Kanäle ist eine neue
Kurz-Sitzung auf den neu gerenderten, gesunden Paketen nötig (Hör-Instanz).

**Analyse-Hilfen (Session, nicht im Repo):** seitenrichtige Ton-Auswertung,
Delta-Periodik, Linien-Kalibrierung; Cache-Dateien
`output_audio/hoersitzung/sitzung_witness_heil/cache/*.wav`.
