# Entscheidungsvorlage §4 — anstehende Hör-/Flag-Entscheidungen (2026-12-30)

**Zweck:** Diese Punkte brauchen eine **menschliche Entscheidung** (§9-Liste,
§V7 „kein stiller Flag-Flip"). Ich habe alles vorbereitet, was autonom
vorbereitbar ist — hier die Punkte mit Optionen und Empfehlung. Kein Punkt
wird ohne Ihr Sign-off aktiviert.

---

## 1. Declick (Knackser) — LUECKE, A/B-Neumessung offen
**Vorbereitung erledigt:** Die 28.11.-Urteile sind durch Lautheits-Konfundierung
invalidiert (dokumentiert); pegel-gematchte 1-s-Proben sind der nächste
erzeugbare Schritt (Roadmap 3.4).
**Ihre Entscheidung:** Sollen die pegel-gematchten Proben erzeugt und ein
A/B-Kanal-Satz für §4 vorbereitet werden? (Ja/Nein — ich erzeuge dann die
Proben und lege die Paare bereit; das Urteil bleibt bei Ihnen.)

## 2. Decrackle — Deployment-Entscheidung
**Stand:** `final_infer.pt` (deployt) vs. `vinylnet_base_best.pt` (Kandidat).
**Klangwirksam** ⇒ §4-Pflicht.
**Ihre Entscheidung:** A/B-Hörvergleich der beiden Modelle anstoßen? (Empfehlung:
ja — Decrackle ist nach Denoise der größte Register-Hebel.)

## 3. Declip — Hörblock v2 ist fertig (12/12)
**Stand:** §4-A/B menschlich bereit; Flag `use_aspade_declipper` bleibt AUS.
**Ihre Entscheidung:** Hörblock abnehmen (GO ⇒ Flag-Freigabe, NO-GO ⇒ Flag
bleibt AUS).

## 4. DRT-16 / UTMOS-F8 — Flag-Flip
**Stand:** `gate_bestanden=false` (r_finetune 0.1365 < 0.15, Vorsprung +0.2406).
**Ihre Entscheidung:** §4-Hör-Gate durchführen und über den Flip entscheiden
(§V7: kein stiller Flip).

## 5. D-K0-8 — Material-Klassifikator: Rechteinhaber-Freigabe vs. Synthetik
**Stand:** `models/medium_shallow_v1.joblib` (K0, stilles Kapital) wartet auf
Datenaufbau SOTA-M18 (Label ≥ ~50/Klasse). Vinyl/Tape-Synthetik erledigt
(12.11.); offen: **Rechteinhaber-Freigabe vs. Synthetik**.
**Ihre Entscheidung:** Datengrundlage festlegen:
- **A) Synthetik** (empfohlen): schnell, deterministisch, keine Rechte-Klärung
  nötig — aber Domain-Gap zu echtem Material
- **B) Rechteinhaber-Freigabe**: echtes Material, bessere Domäne — aber
  Freigabe-Prozess, Dauer offen

---

## Hinweis zur Reihenfolge
Die Punkte 1–4 sind Hör-Entscheidungen (§4), Punkt 5 eine Daten-Entscheidung.
Alle fünf sind **nicht blockierend** für die laufenden Ketten
(Daten-Expansion crackle → Studio-2026-Ablation → Kette-3b).
