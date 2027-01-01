# Wohlklang-Roadmap 2026 (2026-12-31)

**Ziel:** Optimaler Wohlklang für das menschliche Gehör aus jedem Import-Song.
**Basis:** Wohlklang-Audit (2026-12-31), §G14-Priorität (Schadensfreiheit → Hörbarkeit → Ordnung → Wohlklang).

## Die ehrliche Kaskade

```
Optimaler Wohlklang = Schadensfreiheit + Natürlichkeit + Hör-Abnahme
                    = (gute Modelle)     + (Guard)       + (§4)
```

**Kern-Befund:** Die Trigger-Raten (26%) sind die KERN-LÜCKE. Sie sind nur durch
**bessere Modelle** (Training + Daten) hebbar — Schwellen-Fixes allein reichen
nicht bei schwach trennenden Modellen (clicks, phase_rotation).

## Priorisierte Roadmap

### Priorität 1: Modell-Qualität (die Schadensfreiheit) — LÄUFT
| Maßnahme | Status | Ziel |
|---|---|---|
| Training der 6 Lücken-Köpfe (resize-arch) | ⏳ läuft | 65/65 Abdeckung |
| Resize-Training der 16 Klassen | ⏳ läuft | Musiktreue |
| Gradient-Clipping (Loss-Explosion) | ✅ implementiert | stabiles Training |
| Trigger-Kalibrierung (DRT-11a/11b) | ✅ Methode steht | 95%+ Trigger |
| Trainingsdaten erweitern (authentisch) | ⏳ läuft | robuste Modelle |

### Priorität 2: §4-Hör-Abnahme (die Instanz) — VORBEREITET
| Maßnahme | Status | Ziel |
|---|---|---|
| §4-Hör-Proben (6 Lücken) | ⏳ automatisch | Hör-Entscheidung |
| §4-Hör-Proben (16 Klassen) | ✅ vorhanden | Flag-Flips |
| Flag-Flips (Default AUS → AUS→EIN) | ⏸️ nach §4 | Produktiv-Wirkung |

### Priorität 3: Modell-Treue (die Qualität) — TEILWEISE
| Maßnahme | Status | Ziel |
|---|---|---|
| Treue-Messung (r/SDR) | ✅ (9/23 Köpfe r≈0,99) | alle Köpfe treu |
| Treue-Gate (r > 0.95) | ⏳ zu etablieren | nur treue Köpfe aktiv |
| Qualitäts-Gate (früher Beweis) | ⏳ läuft | Erfolgs-Kontrolle |

### Priorität 4: Natürlichkeit (der Schutz) — FERTIG
| Maßnahme | Status | Ziel |
|---|---|---|
| Natürlichkeits-Guard (§G14) | ✅ integriert | kein Overprocessing |
| Audibility-Gate (Maskierung) | ✅ (D-K3-184/185) | nur hörbares |
| Never-worsen (FPR 0%) | ✅ verifiziert | keine Reparatur auf clean |

## Der Weg zum Ziel

```
JETZT:    Modelle trainieren (Lücken + resize) + Hör-Proben erzeugen
DANACH:   Treue + Trigger verifizieren (das Qualitäts-Gate)
DANN:     §4-Hör-Abnahme → Flag-Flips (die Wirkung ins Produkt)
ERGEBNIS: 65/65 authentisch + natürlich + hörbar = optimaler Wohlklang
```

## Die ehrliche Einschätzung

> **Aurik ist im Wohlklang-Schutz stark** (Natürlichkeit, Audibility, Never-worsen)
> **aber in der Schadensfreiheit begrenzt** (26%). Der Weg führt über bessere Modelle
> (Training + Daten). Die technischen Guards sind bereit, sobald die Defekte erkannt
> werden. Die §4-Hör-Abnahme ist die letzte Instanz.

## Aktive Automatik (läuft)

- Lücken-Pipeline (6 authentische Defekte: Daten → Detektoren → Köpfe)
- Resize-Training (16 Klassen, Musiktreue)
- SOTA-2026-Kette (Treue + Trigger + Abschluss-Bericht)
- §4-Hör-Proben-Kopplung (automatisch)
- Qualitäts-Gate (früher Erfolgs-Beweis)
