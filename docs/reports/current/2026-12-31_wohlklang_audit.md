# Wohlklang-Audit: Was fehlt / was falsch ist (2026-12-31)

**Ziel:** Optimaler Wohlklang für das menschliche Gehör aus jedem Import-Song.
**Methode:** Systematische Analyse des vollen Pfads (Import → Analyse → Reparatur → Export)
nach §G14-Priorität (Schadensfreiheit → Hörbarkeit → Ordnung → Wohlklang).

## Gesamt-Bewertung

| Priorität | Dimension | Ist-Zustand | Bewertung |
|---|---|---|---|
| 1. Schadensfreiheit | Trigger-Raten | **26% Mittel** | ❌ KERN-LÜCKE |
| 2. Hörbarkeit | Audibility-Gate | ✅ D-K3-184/185 | ✅ optimal |
| 3. Ordnung | Natürlichkeit | ✅ Guard integriert | ✅ optimal |
| 4. Wohlklang | §4-Hör-Abnahme | ❌ fehlt | ❌ offen |

## ❌ LÜCKE 1 (Kritisch): Schadensfreiheit nur 26%

**Gemessen (Produktions-API, sota95_verifikation.py):**
```
hum 96% | wow 68% | dropouts 60% | tape_splice 40% | groove_echo 32%
sibilance 44% | clicks 16% | phase_rotation 4%
dropout_oxide / tape_head_clog / crackle / transport_bump 0%
MITTEL: 26%
```

**Folge:** ~74% der Defekte bleiben unerkannt → Schadensfreiheit verfehlt.
**Ursache:** Die DRT-11a/11b-Trigger-Kalibrierung ist nur auf wenige Klassen angewandt.

## ❌ LÜCKE 2 (Kritisch): §4-Hör-Abnahme fehlt

Die menschliche Hör-Entscheidung (Hörordnung) ist noch nicht erfolgt:
- Flag-Flips bleiben gesperrt (Reparaturen wirken nicht im Produkt)
- Kein finaler Wohlklang-Nachweis (Metriken sind Zeugen, nicht die Instanz)
- Hör-Proben werden automatisch erzeugt (läuft), Abnahme ausstehend

## ❌ LÜCKE 3 (Wichtig): Modell-Treue nicht skaliert

Die Treue (r≈0,99, D-K3-183) ist nur bei 9/23 Köpfen bewiesen. Die anderen
keine Treue-Messung → potenziell untreue Reparaturen.

## ✅ Was KORREKT ist (Stärken)

- Audibility-Gate (nur hörbares reparieren, Maskierung statt Mess-Null)
- Natürlichkeits-Guard (§G14 Overprocessing-Schutz, integriert in unified_restorer_v3)
- Never-worsen (keine Reparatur auf clean, FPR 0% verifiziert)
- Authentische Defekt-Rezepte (physikalisch korrigiert, D-K3-194)
- Determinismus (Seed 42, §G5)

## ⚠️ Suboptimale Punkte

1. Trigger-Kalibrierung unvollständig (nur 9 Klassen)
2. Loss-Explosion im Training (Gradient-Clipping implementiert)
3. Restaurierung langsam (Datenerzeugung = Engpass)

## 🎯 Priorisierte Maßnahmen

```
1. TRIGGER-RATEN auf 95%+ (Schadensfreiheit)     ← KERN-LÜCKE
   DRT-11a/11b-Methode auf alle 65 DefectTypes anwenden

2. §4-HÖR-ABNAHME (die Instanz)                   ← die Entscheidung
   Hör-Proben werden erzeugt, Abnahme vorbereiten

3. TREUE auf alle 23 Köpfe skalieren               ← die Qualität
   resize-arch + Treue-Gate (r > 0.95)

4. NATÜRLICHKEIT durchgängig aktiv                ← der Schutz
   Guard integriert, in allen Läufen wirksam
```

## Kernaussage

> Aurik ist technisch stark (Authentizität, Natürlichkeit, Audibility) aber in der
> **Schadensfreiheit unvollständig** — nur 26% der Defekte werden real erkannt.
> Das ist die einzige kritische Lücke für optimalen Wohlklang.

**Nächster Schritt:** Trigger-Kalibrierung auf alle 65 (DRT-11a/11b).
