# tape_head_level_dip-Hörproben: Datenbefund 2026-12-14

**Kontext:** `erstelle_witness_kopf_hoerproben.py --klassen tape_head_level_dip,groove_echo`
lieferte am 2026-12-14 (nach dem Lade-Fix D-K3-180) erneut **0 gültige Paare** je Klasse.
Diese Diagnose klärt die Ursache und empfiehlt den nächsten Schritt.

## Gemessene Fakten (alle Messungen deterministisch, Belege in /tmp/witness_diag*.txt)

1. **Detektor gesund.** Der Witness-Detektor
   (`models/witness_tape_head_level_dip/witness.pt`, Flags rms_skip=false,
   flat_top=false) bewertet die **Original-Region-Dateien**
   (`data/klassen_paare/tape_head_level_dip/*_schaden.wav`) mit
   **P = 0,9996** (Stichprobe 6/6). Der Kopf-Trigger funktioniert also.

2. **Voll-Songs tragen die Defekte nicht (mehr).** Der Detektor bewertet die
   Region an den Manifest-Offsets im Voll-Song
   (`~/Musik/schadens_proben_k398/<titel> (<rezept>).wav`) mit
   **P = 0,0004** — „kein Schaden detektiert". Der Fallback (Trigger-Suche über
   Voll-Song + Rezept-Fenster amp_drift/kassette/vinyl) findet ebenfalls
   nichts über der Schwelle.

3. **Region-Datei ≠ Voll-Song-Ausschnitt.** Der Roh-Ausschnitt des Voll-Songs
   an `start:end` (48-k-Einheiten, z. B. Boogie clipping 18240:30240, 12000
   Samples) und die gleich lange Region-Datei korrelieren mit **0,034**
   (max|diff| = 0,98) — inhaltlich unverwandt. Die Region-Dateien sind
   synthetische Klassen-Defekt-Fenster, die in den aktuellen Voll-Songs an
   diesen Offsets nicht vorkommen.

4. **Kein Regenerations-Drift.** `~/Musik/schadens_proben_ganz/` und
   `~/Musik/schadens_proben_k398/` sind je Titel byte-identisch (md5 gleich,
   z. B. Boogie clipping `bc1cd4ba…`). Die Offsets zeigen also nicht auf
   „verschobene" Defekte — der Defekt fehlt schlicht im Voll-Song.

5. **Hör-Sitzungs-Pfad intakt.** `hoersitzung.py bauen` akzeptiert Blöcke nur
   mit wirksamen Paaren (A≠B, Qualitäts-Filter Regionen-Anteil ≤ 0,9,
   Lokalitäts-Guard). 0 Paare ⇒ Block „zurückgestellt" (korrekt, fail-closed).

## Interpretation

Die k398-Voll-Songs (`schadens_proben_k398`) wurden aus den einfachen
Schadens-Rezepten (clipping/kassette) erzeugt und enthalten **keine
eingebetteten Klassen-Defekte** (tape_head_level_dip, groove_echo u. a.).
Die Region-Dateien in `data/klassen_paare/<klasse>/` stammen aus einer
früheren Defekt-Synthese, deren Offsets nicht (mehr) in die aktuellen
Voll-Songs abbilden. Damit kann der Erzeuger für diese Klassen prinzipbedingt
keine Paare liefern — unabhängig vom Lade-Fix.

## Empfehlung (Zielkonflikt-frei, kollidiert mit D-K3-183-Lane)

Option A (bevorzugt, sauber): Klassen-Defekte deterministisch in die
Voll-Songs einbetten (k398-Insertions-Pipeline) und das Region-Manifest aus
derselben Einbettung schreiben — Offsets und Inhalte sind dann per
Konstruktion konsistent (passt zum Ausrichtungs-Vertrag D-K3-183 vom
2026-12-14; dort einordnen).

Option B (schneller Übergang): Im Erzeuger für Kandidaten ohne
Detektor-Trigger im Voll-Song die **Region-Datei selbst** als Defekt nutzen:
an den Manifest-Offsets (oder einer deterministisch gewählten, detektorfreien
Stelle) in den Voll-Song-Kontext splicen — A = Kontext mit eingefügtem
Original-Defekt, B = Kontext mit Witness-Reparatur. Beide Seiten durchlaufen
den bestehenden Qualitäts-Filter (A≠B, Anteil ≤ 0,9). Nachteil: A ist dann
ein „künstlich eingefügter" Defekt, kein natürlich entstandener.

## Status

- tape_head_level_dip + groove_echo: **0 gültige Paare, zurückgestellt** —
  Hörsitzung für diese Kanäle erst nach Option A oder B möglich.
- Erzeuger, Hörwerkzeug und Detektor sind funktionsfähig; es fehlt nur die
  konsistente Voll-Song-Defekt-Einbettung.
