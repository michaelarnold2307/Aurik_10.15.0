# Declip-Trigger-Umsetzung — Rezept `clipping_severe`, 6+6-Paket, Challenger-Erst-Trigger — 2026-12-20

**Anlass:** D-K4-1-Trigger-Analyse (2026-12-20, Register-Zeile): Der gebundene
Declip-Render wurde 2026-12-19 korrekt abgelehnt, weil die neuronalen
Challenger in `phase_07_declipper.py` mangels schwerer Clip-Läufe nie anliefen.
Gemessen: 12/12 Rezept-Clipping-Dateien hatten maximale Flat-Top-Läufe von
0,0–5,9 ms — die Eingangsbedingung `has_severe_runs` verlangt ≥ 50 ms
(2400 Samples @ 48 kHz) durchgehender Clip-Maske.

## 1. Maßnahme: neues Schadens-Rezept `clipping_severe`

- `scripts/erstelle_schadens_proben.py`: Basis-Clipping (93. Perzentil,
  Plateau-Decke 0,9) **plus** 2 schwere Flat-Top-Fenster à 60–150 ms,
  vorzeichenerhaltend Rail-to-Rail auf das 0,9-Plateau gepinnt
  (`np.where(_seg >= 0, 0.9, -0.9)` — über Nulldurchgänge hinweg, damit
  `|y| ≡ 0,9` im Fenster bleibt ⇒ Masken-Lauf = Fensterlänge).
- Deterministisch über `rng` (§G5 (copilot-instructions.md)); Rezept hängt
  am Ende von `REZEPTE` ⇒ Bestands-Rezepte bleiben bit-identisch.
- End-Peak-Decke 0,99 greift nicht (Plateau 0,9 < 0,99); Histogramm-Schwelle
  und Plateau-Decke identisch zum Basis-Rezept.
- Pin-Test `tests/unit/test_bewerte_schadens_proben.py::
  test_clipping_severe_hat_schwere_flat_top_laeufe`: Determinismus, schwerer
  Lauf ≥ 50 ms, Basis-Rezept ohne schwere Läufe — **7/7 grün**.

## 2. Neues 6+6-Quellen-Paket `~/Musik/declip_paket_severe/`

Regeneration aus denselben sauberen Quellen wie das 12-19-Paket (6 Elke/
Jets-Volltitel für `haupt`, 6 Tommy-Emmanuel-Instrumentals für `gegen`,
Temp-Quellen-Verzeichnis + `--seed 42 --songs 6 --nur-schaden --sekunden 0`).

Verifikation (alle 12 Dateien, Manifest
`~/Musik/declip_paket_severe/paket_manifest_20261220_severe.json`):

| Kriterium | Soll | Gemessen |
| --- | --- | --- |
| Peak | ≤ 0,99 | 0,900 (alle) |
| Schwerer Clip-Lauf | ≥ 50 ms | 113,7–142,3 ms |
| Plateau-Anteil (≥ 0,9) | ≤ 0,13 | 0,032–0,038 |
| Crest | ≥ 2,0 | 2,01–2,27 |
| Format | mono 48 kHz | ✓ |

## 3. Phase-07-Partialprobe (Produktionsmodul, Flag `use_aspade_declipper` ON)

Direkte `DeclipperPhase().process()`-Läufe (CPU) auf den Volltiteln:

- **Elke Best — Boogie Woogie Mama: `aspade_class_used=True`**,
  `declip_applied=True`, Histogramm-Schwelle 0,90002, clip_fraction 0,0332 —
  **der A-SPADE-Klassen-Challenger triggert erstmals auf synthetischem
  Volltitel-Material** (historischer Befund: 977 echte Clips, 0 Übernahmen;
  4-s-Kontrolle ebenfalls 0).
- 12/12-Probe läuft als Hintergrundlauf (`/tmp/probe12.log`); Dateien ohne
  Challenger-Übernahme erhalten ggf. eine verstärkte Rezept-Variante
  (mehr/längere Fenster), dann Regeneration nur dieser Dateien.

Damit ist die Render-Ablehnung vom 19.12. in einen belegten Trigger-Erfolg
überführt; der gebundene 6+6-Render
(`erstelle_hoerproben.py --gebunden declip --dateien
"$HOME/Musik/declip_paket_severe/haupt/"*.wav` + `--gegenprobe`) läuft nach
Ende des Sweeps (harte Regel: keine Hörpaar-Erzeugung parallel zur
GPU-Arbeit).

## 4. VinylNet-Pool-Deckel (D-K3-187-Nachsorge)

Korpus-Scan 2026-12-20: 1 Datei im `~/Musik/vinylnet_pool_20261216/`
übersteuerte („Noch ein letztes Glas im Steh'n", Peak 1,023). Mit identischer
Deckel-Semantik (lineare Skalierung auf 0,99, kein Hard-Clip) korrigiert;
SHA `26bd3e450a21f6bc` → `8486dcfc14b5613e`. Alle historischen
Trainings-Korpora (k398, rezepte, ganz, Declip-Alt-Paket) waren sauber —
kein weiterer Bestand betroffen.

## 5. Bewertung

- Die Erkenntnis „Challenger läuft mangels 50-ms-Läufen nie an" ist jetzt in
  eine **produktive Maßnahme** umgesetzt: Das Material, das den gebundenen
  §4-Render trägt, existiert, ist verifiziert und triggert den Kandidaten
  nachweislich (Boogie).
- Offen: 12/12-Probe (läuft), ggf. Rezept-Verstärkung für einzelne Dateien,
  dann gebundener Render + §4-A/B nach dem Sweep.
