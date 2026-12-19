# Hörer-Bericht Sitzung sitzung_witness_heil (b50c8cd3280c) — 2026-12-16

**Hörer:** Michael · **Anker:** 5/6 gültig · **Urteile:** über alle Witness-Blöcke
Bestand bevorzugt (15 Blöcke 0:6 signifikant für Bestand, hum_gegenprobe 1:5,
vinylnet 0:3) — **kein Flag-Flip** (konsistent mit allen gesunden Vorgänger-Sitzungen).

**Hörer-Bericht (verbatim-Ergebnis der Hör-Instanz):** „Ich habe oftmals
Rechtecksignal gehört. Eigentlich hat diese Probe klanglich jedesmal
überzeugt, wurde jedoch durch das Rechtecksignal zunichte gemacht."

**Maschinelle Prüfung (4 Ebenen):**
1. Sitzungs-Gesundheits-Gate (`pruefe_stimuli_gesundheit.py --sitzung`):
   alle Blöcke `zerstört=0` — Exit 0.
2. Ganzdatei-Signatur (alle 126 Cache-Dateien): kein hartes Plateau, keine
   Decke bei 0,90/0,95/0,999, kein Crest < 1,9.
3. Lokale Fenster-Analyse (0,5 s gleitend): nur 3 Fenster mit Crest < 1,5
   (hum/wow-Inhaltsfenster, spitze ≤ 0,32, kein Plateau) — kein Rechteck.
4. Fein-Audit der REPARATUR-Hälften (0,1-s-Fenster, 50 % Überlappung, nach
   Lücken-Detektion): 0 Rechteck-Fenster (kein Plateau, keine Decke ≥ 0,90;
   nur 3 hum/wow-Inhaltsfenster mit Crest 1,37–1,38).

**Urteils-Muster:** roh exakt 3:3 je Witness-Block = nach Entblindung
konsistent BESTAND gewählt (die Bestand-Seite lag random auf Taste 1/2) —
kein Zufall, keine Unsicherheit; das gehörte „Rechtecksignal" kann nur die
Reparatur-Seite (Kandidat) oder die Wiedergabe-Kette betreffen; im Kandidat-
Audio ist es messbar nicht vorhanden.

**Einordnung (erste Fassung — widerlegt, siehe Korrektur):** ~~Die
Rechteck-Wahrnehmung ist in der Wellenform NICHT auffindbar.~~ Die vier
Prüf-Ebenen oben suchten nur Amplituden-Signaturen (Plateau, Decke, Crest)
und konnten einen Pegel-**Einbruch** prinzipiell nicht sehen. Die damals
genannten Kandidaten-Ursachen (a) Wiedergabe-Kette und (b) Rechteck-Charakter
des Schadenmaterials sind durch die Messung unten überholt.

## Korrektur 2026-12-16 (seitenrichtige Neuanalyse)

Das gehörte „Rechtecksignal" ist ein **Musik-Aussetzer auf der
Reparatur-Seite**: Im 1-s-Reparaturfenster lag der Kandidat lokal um 8 bis
41 dB unter dem Schaden, mit nur 10 ms Crossfade (rechteckige
Pegel-Hüllkurve). Der Pegel-Loch-Arm der Gesundheitsprüfung (Schema
`aurik.stimuli_gesundheit/2`, Grenze −6,02 dB) findet ihn in **46 von 108
Witness-Versuchen** dieser Sitzung — 7 Gegenprobe-Blöcke vollständig
(compression_artifacts, dropout_head_contact, hum, sibilance,
sticky_shed_residue, tape_head_clog, wow; Stimuli vom 09.12., vor dem
Energie-Guard) und witness_wow 4/6. Beleg:
`docs/reports/current/2026-12-16_stimuli_gesundheit_witness_heil_v2.json`;
Ursachen-Analyse und Korrektur:
`docs/reports/current/2026-12-16_witness_repair_tonal_befund.md`.

Die Aussage „im Kandidat-Audio ist es messbar nicht vorhanden" ist damit
**falsch**. Die Hälften-Angabe des Hörers passt nicht systematisch zur
Kandidat-Seite, weil die Reihenfolge je Versuch randomisiert ist.

**Gültigkeit (§8d Hörordnung):** Die Urteile der 8 Loch-Blöcke sind als
Qualitätsurteil über die Köpfe ungültig — die Produktion liefert diese
Reparaturen seit dem lokalen Pegel-Loch-Guard nicht mehr (Kopf-Output wird
verworfen, Durchlauf bit-identisch). Gültig bleiben die Bestand-Urteile der
11 lochfreien Blöcke. Die No-Flip-Lage bleibt unverändert (Flag AUS, kein
Flip ohne gültige Hör-Belege); die betroffenen Kanäle brauchen eine neue
Kurz-Sitzung auf neu gerenderten, gesunden Paketen.
