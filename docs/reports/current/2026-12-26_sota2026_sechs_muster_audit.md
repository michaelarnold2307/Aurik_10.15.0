# Audit: Sechs Muster für optimalen Wohlklang — SOTA-2026-Status (2026-12-26)

> User-Frage: „Erreicht Aurik diese Punkte uneingeschränkt? Falls nicht, sorge
> SOTA 2026 dafür, dass die Frage zu jedem Unterpunkt positiv beantwortet
> werden kann.“ — Antwort je Punkt mit Beleg; nicht autonom schließbare Punkte
> sind als §4-menschlich markiert (maximal vorbereitet).

## Punkt 1 — Ziel ist Hörbarkeit (Maskierungsschwelle), nicht Messwert

**Verdikt: JA (überwiegend) — Infrastruktur vorhanden und verdrahtet;**
Verifikations-Buchung offen (D-K4-21).

- `backend/core/erb_auditory_masking.py`: ERB-/Bark-basiertes Maskierungsmodell.
- Verdrahtet in: `backend/core/sota_warning_prevention.py` und
  `backend/core/perceptual_salience.py`; Schwellwert-Evidenz fließt über
  `threshold_evidence` in die uv3-Gates (worldclass_composite_gate).
- Rest-Lücke: kein automatisierter Beweis, dass JEDES Defekt-Gate die Maske
  (statt absoluter Pegel) als Stopp-Kriterium nutzt — als D-K4-21 gebucht,
  per Audit-Skript nach Sweep-Green prüfbar.

## Punkt 2 — Never-worsen zuerst, Verbesserung danach

**Verdikt: JA für die Schadensfreiheit (erzwungen und real bewiesen);**
Optimierungsseite titelabhängig (D-K3-187, Sweep läuft).

- Erzwungen: delta-basierte Hard-Fails, af_veto, §2.44/§2.49-Rollback auf den
  sicheren Puffer. Der laufende Sweep beweist es live: wo keine sichere
  Verbesserung möglich ist, kommt bit-identisch der Eingang zurück — nie
  schlechter.
- Die „Verbesserung danach“ ist das Wohlklang-Optimum und hängt am
  Sweep-Ergebnis (13/13) + §4-Freigaben.

## Punkt 3 — Getrennte Wahrheiten für getrennte Hörphänomene

**Verdikt: Mechanismus JA (16 Witness-Köpfe verdrahtet), Wirkung AUS bis §4.**

- 16 Witness-Klassen mit eigenem Kopf, Gate-Belege täglich erzeugt
  (neueste `2026-12-25_witness_kopf_gate_*.json` für alle 16).
- Flag-Aktivierung ist normativ an deine Hör-Abnahme gebunden
  (`aus_witness_kopf`) — **nicht autonom schließbar, maximal vorbereitet**
  (Runbook `docs/guides/S4_HOERPAKET_RUNBOOK.md`).

## Punkt 4 — Der Mensch als kalibriertes Messgerät

**Verdikt: Verfahren JA, abgeschlossene Studie NEIN (D-K4-9) — §4-menschlich.**

- Verfahren vollständig: DRT-16 (gepaart, verblindet, n ≥ 10,
  Nichtunterlegenheit), pegel-gematcht (Lehre D-K3-151/154), GO-Kriterium
  5/6 — alles im Runbook.
- Eine normgerechte menschliche Hörstudie existiert noch nicht → der Punkt
  wird **durch deine Sitzungen** positiv beantwortbar, nicht durch Code.

## Punkt 5 — Deterministische Wiederholbarkeit

**Verdikt: JA für den Produktions-Signalpfad (heute weiter geschlossen).**

- Geschlossen 2026-12-24/25: Seeds in 4 Trainings-/Stimulus-Generatoren
  (`--seed 42`/`AURIK_SEED`), MultiObjectiveOptimizer (`seed=42`),
  `hash()`-Seed entfernt.
- Bereits vorher deterministisch: Humanization-Seed aus Audio-Hash
  (`klang_guards.py`), `default_rng(seed=42)` im Excellence-Optimizer,
  GPU/CPU-Paritäts-Registry (§III.9 (copilot-instructions.md)).
- Repo-Scan (1000 Treffer, 80 Dateien): ausschließlich Demo-/Selbsttest-
  Helfer (`_demo_`-Funktionen, Test-Audio-Generatoren) — kein
  Produktions-Signalpfad betroffen; als Hygiene-Buchung in D-K4-21 vermerkt.

## Punkt 6 — Die physikalische Wand wird respektiert

**Verdikt: Prinzip JA (kodifiziert), Beleg offen (DRT-8, Stufe 5).**

- Kodifiziert: Declipper = Inferenz, nicht Rekonstruktion (vernichtete
  Information wird plausibel geschätzt und unterliegt dem strengsten Gate);
  Clipping-Decke statt Hard-Clip; Soft-Knee überall.
- Offen: DRT-8-Messung n ≥ 10 für den Declipper + die übrigen
  Paritäts-Lücken — Messkampagne in Stufe 5, nach Sweep-Green.

---

**Gesamtantwort:** Die Punkte 1, 2 (Schadensrichtung), 5 und 6 (Prinzip)
können **heute mit Beleg positiv** beantwortet werden. Die Punkte 3, 4 und
der Wirkungsbeleg von 6 sind normativ an deine Hör-Sitzungen gebunden und
sind **maximal vorbereitet** (Runbook + Gate-Belege + Messpläne) — sie werden
durch deine §4-Abnahmen positiv beantwortbar, nicht durch weiteren Code.
