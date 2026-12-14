# Hörsitzung — ein Befehl, keine Programmierarbeit

Ersetzt das manuelle Anhören einzelner Pakete (Declip, Witness-Köpfe, M5, Stereo, Dereverb).
Normativ: Spec 07 §8.8. Das Werkzeug erzeugt Evidenz, **bucht aber nie ein Flag** und
fingiert nie ein Urteil.

## Ablauf

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
python3 -B scripts/hoersitzung.py --hoerer DEINNAME
```

Der Befehl baut die Sitzung beim ersten Aufruf (wenige Sekunden), spielt alle Proben
verblindet ab und wertet am Ende automatisch aus. Ohne Argumente: `los`.

- Ort: `output_audio/hoersitzung/sitzung_s42/` (git-ignoriert).
- Dauer: im Plan angegeben (aktuell ≈ 5 Minuten für 12 Proben, davon 6 Kontrollen).
- Abbrechen jederzeit mit `q`; derselbe Befehl setzt genau dort fort (jede Antwort ist sofort gesichert).

## Hörumgebung (einmalig)

Gute Kopfhörer, ruhiger Raum, Systemlautstärke einmal einstellen (die erste Probe ist
dafür gedacht) und nicht mehr verändern. Keine Klangregler/Enhancer.

## Tasten

| Taste | Wirkung |
|---|---|
| `1` / `2` | die erste / zweite Hälfte klingt besser (natürlicher, angenehmer) |
| `=` | kein hörbarer Unterschied |
| `w` | Probe wiederholen |
| `z` | letzte Antwort zurücknehmen |
| `p` | Pause |
| `q` | beenden (fortsetzbar) |

Jede Probe besteht aus zwei Hälften mit 0,8 s Stille dazwischen. Du erfährst nie, was
Bestand und was Kandidat ist. Zwischen den echten Paaren liegen Kontrollen (Tiefpass-Anker
und identische Paare); sie entscheiden, ob dein Urteil gültig ist.

## Ergebnis lesen

`ergebnis/bericht.md` (Übersicht), `ergebnis/hoer_verdikt_<block>.json`
(`aurik.ab_stats/2`, **beschreibende Statistik**, nicht flag-buchbar),
`ergebnis/hoerbeleg_<kanal>.json` (`aurik.hoerbeleg/1`, Hauptblock mit beigelegter
Gegenprobe — der einzige buchbare Beleg) und `ergebnis/signoff_entwurf_<block>.md`
(nur bei buchbaren Blöcken; **Maintainer Sign-off: AUSSTEHEND** — der Maintainer füllt ihn aus).

Buchbar ist ein Block nur, wenn alles zutrifft: signifikant **für den Kandidaten**
(exakter Vorzeichentest, p < 0,05), gültiger Hörer (Anker-Quote ≥ 0,75), alle Paare
beurteilt, kein simulierter Lauf, Flag vorhanden **und** (seit 10.15.3, Befund 2026-12-14):

- eine eigene, ebenfalls signifikante **Gegenprobe** `<block>_gegenprobe` auf fremdem
  Material (andere Titel, anderes Audio, andere Renderquellen; D-K3-161),
- **Renderbindung** jedes Paars beider Blöcke: ein `aurik.hearing_render/1`-Beleg aus
  einem frisch gestarteten Interpreter, derselbe Kanal, dasselbe Renderziel und dasselbe
  Flag wie der Block. Alt-WAVs ohne Renderbeleg (z. B. `witness_kopf/`, Declip-Altpaket)
  bleiben hörbar, sind aber kein Modellbeleg und nie buchbar.

Die strukturellen Gründe gegen eine Buchung stehen je Block in `buchungs_luecken` und im
Bericht unter „Signifikant für den Kandidaten, aber nicht buchbar“. Ein signifikantes
Votum für den Bestand bucht nichts. Auch ein buchbarer Block ist nur ein
Komponentenbeleg für die gehörten Paare — keine Gesamtketten- und keine Panelfreigabe.

## Gebundene Hörblöcke erzeugen

```bash
.venv_aurik/bin/python -B scripts/erstelle_hoerproben.py --gebunden <kanal> --ausgang <neu> --anzahl 6
.venv_aurik/bin/python -B scripts/erstelle_hoerproben.py --gebunden <kanal> --gegenprobe --ausgang <neu> --anzahl 6
```

`<kanal>` ist `cantus`, `m9`, `bigvgan_d3`, `declip` oder eine registrierte Witness-Klasse.
Jedes Paar entsteht in einem neuen Interpreter aus einer vollständigen Quelldatei; die
Gegenprobe wählt automatisch nur Titel, die der Hauptblock nicht belegt (der Erzeuger
lehnt gemeinsames Material ab). Die Sitzung liest gebundene Sets aus `manifest.json`
(`--proben <neu>`); ein gebundener Block ersetzt ein gleichnamiges Alt-Paket (Warnung im Log).

## Buchen (nur wenn der Bericht „buchbar“ ausweist)

```bash
.venv_aurik/bin/python -B scripts/flag_freigabe.py \
  --flag <flag-aus-dem-bericht> \
  --verdikt output_audio/hoersitzung/sitzung_s42/ergebnis/hoerbeleg_<kanal>.json \
  --signoff <ausgefüllter-signoff.md>
```

`flag_freigabe.py` rendert jedes Paar erneut gegen den Produktionsvertrag und vergleicht
exakt; erst dann gilt der Hörbeleg. Der Commit des Flag-Flips verlangt zusätzlich
`--commit --system-abnahme <Beleg>` (Gesamtketten-Abnahme, Abnahme-Tier 1,
§G15 (copilot-instructions.md)). `aurik.ab_stats/1|2`-Belege sind nur noch Statistik.

## Zurückgestellte Blöcke

**Zerstörte Stimuli (Gesundheits-Gate, seit 2026-12-14):** Jede Hälfte wird vor dem
Abspielen mit `scripts/pruefe_stimuli_gesundheit.py` geprüft. Als zerstört gilt eine Hälfte
mit Crest-Faktor < 2 und mehr als 30 % Samples auf ±1 oder auf Plateaus — ein solches Paar
wird ausgeschlossen, ein Urteil darüber wäre ein Urteil über einen Generatorfehler.
Anlass: Die Witness-Hörproben ab 2026-11-28 14:30 waren durch einen Lade-Fehler fast
vollständig Rechtecksignale, das alte raum-Rezept übersteuerte um rund +23 dB
(D-K3-180/181 (SOTA_DEFICIT_REGISTER.md), Beleg
`docs/reports/current/2026-12-14_witness_stimuli_rechteck_befund.json`). Die darauf
entstandenen Verdikte tragen `stimuli_gueltig: false`; `flag_freigabe.py` lehnt sie ab.
Einzelprüfung vor einer Sitzung:

```bash
.venv_aurik/bin/python -B scripts/pruefe_stimuli_gesundheit.py --sitzung output_audio/hoersitzung/sitzung_s42
.venv_aurik/bin/python -B scripts/pruefe_stimuli_gesundheit.py --dateien study_stimuli/hoerproben/witness_kopf/*/*.wav
```

Exit 3 bedeutet: mindestens ein zerstörter Stimulus — neu erzeugen, nicht anhören.

**Zu kurz zum Hören:** Blöcke mit weniger als 2 s je Hälfte werden nicht abgespielt (auch
nicht mit `--auch-nicht-entscheidbare`); über isolierte Defektregionen ohne Musik ist kein
Wohlklang-Urteil möglich (Befund 2026-11-22). `scripts/erstelle_witness_kopf_hoerproben.py`
bettet die Region inzwischen in rund 5 s Musik-Kontext ein (2,5 s je Seite).

**Statistisch unentscheidbar:**

Der exakte Vorzeichentest erreicht bei n Paaren höchstens p = 2/2ⁿ; Signifikanz braucht
n ≥ 6 (ohne Gleichstände). Blöcke mit weniger Paaren (Declip 3, Stereo 2, Jitter 1,
Transport 1, Dereverb 5) werden nicht abgespielt — das kostete Menschenzeit ohne
mögliches Ergebnis. Sie brauchen weitere Paare (Nachbau mit
`scripts/erstelle_aspade_hoerpaare.py` bzw. `scripts/erstelle_hoerproben.py`, schwerer
Lauf — nicht während eines laufenden Trainings). Mit `--auch-nicht-entscheidbare`
werden sie trotzdem gehört (nur Hinweis, nie buchbar).

**M5 (Lücken-Synthese) ungültig:** Der Kandidat war ein Vocoder-Resynthese-Lauf einer
Mel-Lücke, die Lücke blieb leer (Befund 2026-11-22: Hörer meldete in allen 12 Proben eine
nicht gefüllte Lücke; gemessen −25…−28 dB gegenüber dem Rest). Paare mit ungefüllter Lücke
werden ausgeschlossen. Ein Vocoder ist kein Inpainter — neu bauen mit einem echten
Inpainter (CQTDiff+/GACELA) als Kandidat; erst dann ist M5 hörbar.

Pakete mit byte-identischen A/B (aktuell: C4/Vocos) werden mit Grund ausgeschlossen; sie
müssen neu erzeugt werden.

## Grenzen

Ein Hörer ist ein Zeuge, kein Panel. Das MUSHRA-Panel n ≥ 30 bleibt über
`scripts/mushra_harness.py` / `scripts/hoerpanel_player.py` offen. Pegel-Toleranz (0,5 dB)
und Anker-Mindestquote (0,75) sind Vorbelegungen ohne Hörpanel-Kalibrierung.
Mehrere Hörer (`--hoerer` je Person, gleiche Sitzung) zählen je Paar per Mehrheit.
