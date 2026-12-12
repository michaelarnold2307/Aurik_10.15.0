# D-K4-17 — Wissenschaftlich begründete Wirkungs-Hypothesen der 11 ungoverned Phasen

**Zweck:** Prior für die nach dem Neu-Sweep geplante D-K3-110-Modus-A/B-Wirkungsmessung.
Jede Hypothese benennt (a) den psychoakustisch/technisch erwarteten Effekt, (b) das
Risiko für den Wohlklang, (c) das Falsifikationskriterium. Quelle: Literatur-/Theorie-Basis,
KEIN Messbeleg — bis zur Messung sind das Hypothesen, keine Wirkungsnachweise (§4-Hörordnung:
Metriken sind Zeugen, die Messung entscheidet).

| Phase | Erwarteter Effekt (theoretisch) | Wohlklang-Risiko | Falsifikationskriterium (Messung) |
|---|---|---|---|
| phase_10_compression | Dynamik-Reduktion senkt Crest; bei Clean-Material ohne Ziel-Defekt ist jeder Eingriff hörbare Verschlechterung (Pumpen, angehobenes Rauschen in Leisepassagen) | Hoch auf cleanem Material | Paar-Vergleich Clean: Phase darf kein hörbares Delta erzeugen (Modus-A-Delta ≈ 0) |
| phase_44_guitar_enhancement | Mitten-Präsenz-Anhebung ~2–4 kHz, genre-gebunden | Koloration auf Klavier/Gesang; Maskierung von Sibilanten | Neutral auf Nicht-Gitarren-Material; nur mit Instrument-Erkennung wirksam |
| phase_45_brass_enhancement | Hochmitten-/Brillanz-Anhebung für Blech | Schärfe-Anstieg (vacil), Hörermüdung bei hohen Pegeln | Schärfe-Proxy darf auf Nicht-Blech nicht steigen; kein Verlust unter Ebene 1 |
| phase_46_spatial_enhancement | Stereo-Breiten-Expansion (Seitensignal-Anhebung) | Phasigkeit/Hohlklang, Mono-Kompatibilitätsverlust (IACC/ITD-Invariante Ebene 1) | Mono-Downmix-Never-worsen; Breite nur innerhalb der Stereo-Invarianten-Grenzen |
| phase_51_drums_enhancement | Transienten-Betonung für Schlagzeug | Klick-Verstärkung — genau der Ziel-Defekt (CLICKS) | Auf declicktem Material darf kein Klick-Energie-Zuwachs entstehen |
| phase_52_piano_restoration | Klavier-Resonanz-/Korpus-Korrektur | Fehlanwendung auf Nicht-Klavier (Koloration) | Neutral auf Nicht-Klavier-Material; nur mit Erkennung wirksam |
| phase_58_lyrics_guided_enhancement | Textgeführte Gesangs-Anhebung (Lyrics-Modell) | Auf Instrumental-/Fremdsprach-Material Fehltrigger; Gesangs-Maskierung der Begleitung | Instrumental: No-Op; Textkonsistenz-Gate (Helfer-Modul) muss greifen |
| phase_62_crosstalk_cancellation | Kanal-Übersprech-Subtraktion (Vinyl/Band) | Entfernt echte Ambience, verengt die Abbildung; Mitte-Höhlung bei Stereo-Mixen | Nur bei gemessenem Übersprech aktiv; Stereo-Breiten-Invariante hält |
| phase_66_stem_targeted_nr | Stem-basierte Rauschunterdrückung (nur separierte Stems) | Separations-Artefakte (Chirping) leaken in den Mix | Stem-Qualitäts-Gate (SI-SDR) vor Anwendung; Never-worsen auf Voll-Mix |
| phase_68_vinylnet_decrackle | ML-Entknistern (VinylNet) — jetzt hinter `use_vinylnet_retrain` verdrahtet (D-K3-178) | Retrain belegt: SI-SDR +4,89 dB, Clean repariert | Wirkungsnachweis = Retrain-Gate (2026-11-23) + §4-Hör-Sign-off |
| phase_interface | Abstrakte Basisklasse — konzeptionell kein Effekt | — | n/a (kein Wirkungsnachweis sinnvoll; Träger-Buchung genügt) |

## Messpriorisierung (Empfehlung für die Modus-A/B-Welle)

1. **phase_10_compression, phase_46_spatial_enhancement, phase_62_crosstalk_cancellation** — höchstes Wohlklang-Risiko (Pumpen/Phasigkeit/Ambience-Verlust), zuerst messen.
2. **phase_51_drums_enhancement** — Klick-Rückverstärkungs-Risiko (Zielkonflikt mit Declick).
3. Instrument-/Genre-Phasen (44/45/52/58/66) — Neutralität auf Fremd-Material messen.
4. **phase_68** — Wirkungsnachweis liegt bereits vor (Retrain-Gate), nur §4 offen.
5. **phase_interface** — konzeptionell n/a.

Konsistenz mit §0b R-1 (Minimal-Eingriff) und D-K3-167 Tier-1: Die Messung entscheidet, welche
Phase abgeschaltet oder als Ablations-Kandidat geführt wird — nicht die Hypothese.
