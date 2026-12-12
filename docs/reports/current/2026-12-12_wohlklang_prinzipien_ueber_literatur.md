# Wohlklang-Prinzipien über die Literatur hinaus — Erkenntnisse, Konsequenzen, Beweis-Pflicht

> **Stand:** 2026-12-12. **Status:** Arbeitshypothesen mit Projekt-Evidenz — KEINE
> publizierten Wahrheiten. Jedes Prinzip trägt seine Beweis-Pflicht (Paar-Nachweis
> nach §4-Muster), bevor es als Behauptung gilt. Belegpflicht gilt unverändert:
> Metriken sind Zeugen, die Hör-Instanz entscheidet (Hörordnung §1).
> Einordnung: Ergänzung zu R-1…R-7 (§0b (copilot-instructions.md)) und dem
> SOTA-2026-Literatur-Kanon (`.kun/research/sota-2026-literatur-kanon.md`).

## P1 — Das Ohr urteilt material-unabhängig über RICHTUNG

**Erkenntnis:** Die §4-Sitzung `1a2d58637244` (2026-12-08, 78 Proben, Anker 4/4)
lieferte Richtung Bestand in 23/25 Blöcken — inklusive aller 11 Gegenprobe-Blöcke
auf einem fremden Song (Secretariat). Das Richtungsurteil („welche Fassung ist
näher am Wohlklang") ist über Material hinweg transferierbar, während die
MOS-Literatur Material-Abhängigkeit behauptet.

**SOTA-Konsequenz (geliefert):** Gegenprobe-Pflicht ist im
`docs/guides/DEREVERB_SIGNOFF_RUNBOOK.md` festgeschrieben (≥ 20 % fremdes
Material, Richtung muss übereinstimmen) und im §4-Sitzungsmuster umgesetzt.
**Offen:** Verallgemeinerung der Gegenprobe-Pflicht in das generische
GO/NO-GO-Protokoll (Vorschlag: Buchung als Regel 3) und die Nutzung der
Transferierbarkeit für die Poweranalyse der D-K3-167-Tier-1-Welle (Poolen
über Material zulässig).

**Beweis-Pflicht:** Replikation mit n≥10 Titeln × ≥2 Hörern je Richtungs-Block,
Gegenprobe ≥ 20 %; dokumentierter Spearman der Block-Richtungen.

## P2 — Determinismus ist eine Klang-Eigenschaft, keine Hygiene

**Erkenntnis:** Der PIN_NORMAL_PROBE-Befund (zwei identische 90-s-Läufe
differierten um max-Δ 0,13–0,72) zeigt: Unterhalb der Hörschwelle (JND) ist
A/B-Optimierung nur wahrhaftig möglich, wenn die Numerik bit-identisch ist
(§G5 (copilot-instructions.md)). Nicht-Determinismus ist Rauschen, das größer
ist als der zu optimierende Effekt.

**SOTA-Konsequenz (geliefert):** Bit-Identitäts-Pins sind in der Welle 1 als
Standard gesetzt (Flutter-Centroid-Vektorisierung ≡ Legacy-Loop;
Poll-Snapshot-Dedupe bit-identisch; BMLD-Default bit-identisch getestet).
**Offen:** Jede Messkampagne (Neu-Sweep, B-Wellen) erhält die
Wiederholungs-Bit-Identität als Vorbedingung im Watchdog-Vertrag (bereits
gelebt, noch zu formalisieren).

**Beweis-Pflicht:** Wiederholungs-Bit-Identität je Messkampagne dokumentieren
(zwei Läufe, SHA-Vergleich der Evidenz-JSONL).

## P3 — Metriken dürfen nur als Zeugen mit Richtungszertifikat aussagen

**Erkenntnis:** D-K3-154: q≈1,0 und never-worsen 1,0, während das Ohr 0:6
signifikant für Bestand stimmt. Konsequenz: Keine Metrik entscheidet über
Klang, bevor sie ihren Spearman gegen das Ohr auf gepaarten Urteilen
nachgewiesen hat (D-K4-9-Muster). Die Literatur lässt MOS-Prädiktoren direkt
urteilen.

**SOTA-Konsequenz (geliefert):** MAPSS-Witness-Gerüst mit
Richtungszertifikat-Kern (`scripts/mapss_witness.py`, 6 Tests, 2026-12-12) —
jeder künftige Zeuge (MAPSS PS/PM, UTMOS) muss das Zertifikat bestehen, bevor
er in Auswertungen aussagt. **Offen:** Zertifikat-Pflicht als Gate für neue
Metriken buchen (D-K4-9-Erweiterung); UTMOS-Kandidat nur über das Zertifikat.

**Beweis-Pflicht:** Spearman ≥ 0,7 auf gepaarten Ohr-Urteilen, n≥10, inkl.
Gegenprobe (P1).

## P4 — Stereo-Defekte sind bis zu 15 dB hörbarer, als Mono-Gates glauben

**Erkenntnis:** D-K3-179: Der Produktions-Defekt-Audibility-Gate kollabierte
Stereo zu Mono (mean über Kanäle), BEVOR er maß — die binaurale Freisetzung
(Durlach 1963, NπS0 ≈ 15 dB) ging verloren. Mono-Gates unter-reparieren
Stereomaterial systematisch.

**SOTA-Konsequenz (geliefert):** BMLD-Gate-Integration hinter
`use_bmld_audibility` (Default AUS = bit-identisch; OR-Regel: lauteres Verdikt
gewinnt; 12 Norm-Tests, Commit 4676ddae). **Audit 2026-12-12:** genau EINE
Kollaps-Stelle existiert (`backend/core/defect_audibility_gate.py:344/348`) —
durch die W6-Verdrahtung umgehbar, Default unverändert. **Offen:** Flip erst
nach §4-Sign-off + DRT-8-Volltitel; danach Audit-Ausweitung auf alle
Vor-Messungs-Pfade (Resampling-, Scanner-Ebene).

**Beweis-Pflicht:** DRT-8-Volltitel-Messung mit/ohne Flag; §4-Sign-off.

## P5 — Artifakt-Evidenz lebt in der nativen Trägerrate

**Erkenntnis:** Resampling 48 kHz → 44,1 kHz interpoliert Flat-Tops weg
(7,0 % → 0,14 % Flat-Top-Anteil, gemessen 2026-12-12). Jeder Declipper, der auf
der Zielrate arbeitet, vernichtet den Beweis, bevor er ihn liest. Detektion
muss VOR jeder Ratenwandlung laufen.

**SOTA-Konsequenz (geliefert):** Flat-Top-Clipping-Witness arbeitet in der
48-kHz-Domäne (D-K4-1 Q-Bewertbarkeit 10/10, Commit 4660d513).
**Offen:** Übertragung auf weitere Defektklassen — Dropout-/Vinyl-Signaturen
auf Rate-Wandlungs-Position prüfen (B-Wellen-Audit: Detektor-Eingang vs.
Resampling-Punkt je Klasse).

**Beweis-Pflicht:** Je Klasse ein Signatur-Erhaltungs-Befund (Rate-invariant
vs. rate-verlustig) mit gemessenen Quoten.

## P6 — Fire-Region-Metriken haben Selektionsbias — nur Ganz-Titel-Gates sind unverzerrt

**Erkenntnis:** Auf Defekt-Fenstern zentrierte Gates überschätzen die Wirkung
systematisch (Selektion auf die behandelte Region). Auriks DRT-8 (Ganz-Titel,
n≥10) existiert genau deshalb; die Literatur-Benchmarks (synthetische
Defekt-Fenster) ignorieren den Bias.

**SOTA-Konsequenz (geliefert):** DRT-8 ist normativ (Spec 26) und wird in der
DRT-16/RX-12-Vergleichsplanung als Ganz-Titel-Pflicht geführt. **Offen:**
Ganz-Titel-Pflicht auch für den RX-12-Vergleich ausdrücklich buchen
(Vergleichs-Belegvertrag), damit keine Fenster-SDR-Aussagen einfließen.

**Beweis-Pflicht:** DRT-16-Konformität des Vergleichs (gepaart, Holdout,
Nichtunterlegenheit, Panel).

## P7 — „Bestmögliche Reparatur" kann Reparatur-Null sein

**Erkenntnis:** Auriks Zielformel priorisiert unumkehrbar Schadensfreiheit →
Hörbarkeit → Ordnung → Wohlklang; der Standard-Eingriff ist 0, wenn der Defekt
unter der Maskierungsschwelle liegt (§G14 (copilot-instructions.md)). Die
Literatur optimiert Distanz-zum-Original; der Eingriffs-Verzicht als optimales
Ergebnis ist dort nicht formalisiert.

**SOTA-Konsequenz (geliefert):** Never-worsen-Guards, No-Op-Standard (D-K3-4
Re-Audit bestätigt), Masken-Fades und Trigger-Domänen-Guards (Welle 1).
**Offen (Kandidat):** `intervention_ratio` als report-only-Transparenzfeld im
Export-Payload (Anteil bearbeiteter Samples) — Vertrauens- und Wohlklang-
Hebel durch Sichtbarkeit des minimalen Eingriffs; Beweis-Pflicht: Korrelation
Eingriffsquote ↔ §4-Urteil.

## Rangfolge der Beweis-Pflichten (nächste Schritte)

1. **P4-Flip-Messung** (DRT-8 nach Sweep-Green) — klangwirksamste offene Pflicht.
2. **P1-Replikation** — Basis für alle Richtungs-Gates.
3. **P5-Klassen-Audit** — B-Wellen-Audit je Defektklasse.
4. **P3-Zertifikat-Gate** — D-K4-9-Erweiterung.
5. **P7-intervention_ratio** — Kandidat nach den Messwellen.
