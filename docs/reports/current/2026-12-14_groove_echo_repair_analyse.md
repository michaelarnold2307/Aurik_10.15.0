# groove_echo-Reparatur: Analyse des 0:6-Hörbefunds 2026-12-14

**Anlass:** Witness-Fokus-Sitzung 5bdf8dd63b67 (Hörer gültig, Anker 3/3):
groove_echo-Reparatur verliert **0:6, p=0,03125 — signifikant für den Bestand**.
Diese Analyse klärt, WAS die Reparatur tut, und leitet den Verbesserungspfad ab.

## Gemessene Fakten (deterministisch, 6 Paare, gesunde 5-s-Stimuli)

1. **Lokalität korrekt:** Nach Gain-Kompensation ändern sich nur ~8 % des
   5-s-Fensters (0,1-s-Region + Crossfade + Reparatur-Ausläufer). Die Paare
   testen also wirklich die Region, nicht eine Voll-Verarbeitung.
   (Die früheren „85–96 %" waren Dither-Rauschen unterhalb der 1e-4-Schwelle.)

2. **Gain neutral:** Least-Squares-Gain B/A = 0,94…1,02 — kein
   Lautheits-Konfound.

3. **Die Reparatur duckt die Region:** RMS-Verhältnis B/A in der Region =
   **0,67…0,95** (Energie-Reduktion 5–33 %); Peaks teils unverändert, teils
   ±20 %. Der Kopf entfernt das Groove-Echo und hinterlässt ein hörbares
   Energie-Loch — der Hörer wertet das zu Recht als Verschlechterung.

4. **Der maschinelle Never-worsen-Gate sah das nicht:** Das Modul prüft nur
   Witness-P (P_out < P_in − 0,02) — ein metrischer Vergleich, der die
   Energie-Reduktion nicht bestraft (ein „repariertes" Echo hat niedrigeres P,
   egal ob musikalisch erwünscht).

## Interpretation

`groove_echo` ist als Defektklasse für Musik zweifelhaft: das Rillen-Echo ist
Teil des Vinyl-Klangcharakters. Der trainierte Kopf unterdrückt es — die
Unterdrückung ist hörbar schädlich. Der Kanal bleibt AUS (Default, korrekt);
das 0:6 ist der Beleg dafür, dass eine Aktivierung ohne Reparatur-Verbesserung
unzulässig wäre.

## Verbesserungspfad (Reihenfolge)

1. **Schwelle anheben:** Nur extreme Echos triggern (Threshold z. B. 0,5 →
   0,9) — die Reparatur beschränkt sich auf Fälle, in denen das Echo eindeutig
   defektartig ist. (Sofort maschinell möglich; erneut gaten + hören.)
2. **Energie-Plausibilitäts-Guard:** Reparaturen, die die Regions-Energie um
   mehr als X dB senken (z. B. > 6 dB) ODER den lokalen Peak anheben, werden
   verworfen (Return None) — der Never-worsen-Gate wird um eine
   Pegel-Plausibilität ergänzt (Muster: D-K3-160 Audibility-Band-Plausibilität).
3. **Retrain mit energie-erhaltendem Ziel:** Ziel = Echo-Komponente entfernen,
   Primärsignal erhalten (Multi-Task-/Residual-Ziel); GPU-Arbeit, nach der
   laufenden Welle einplanen.
4. Bis dahin: Kanal bleibt AUS; Register D-K3-116 trägt den Befund.

## Status

- Beleg: `docs/reports/current/2026-12-14_witness_hoersitzung_groove_echo_verdikt.json`
- Register: D-K3-116 (offen, Flag AUS, Reparatur-Qualität offen)
- tape_head_level_dip analog betroffen (1:5, nicht signifikant; gleiche
  Analyse steht aus — die Paare nutzen denselben Generator).
