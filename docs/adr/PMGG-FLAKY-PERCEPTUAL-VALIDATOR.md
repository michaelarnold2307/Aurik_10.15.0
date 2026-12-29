# ADR-001: PMGG-Flaky — PerceptualValidator Shared-State

**Datum:** 2026-12-29  
**Status:** Umgesetzt  
**Betroffene Module:** `per_phase_musical_goals_gate.py`, `perceptual_reference_validator.py`, `unified_restorer_v3.py`

## Problem

`test_pmgg_best_effort_transparency.py::test_best_effort_action_sets_recovery_attempted_in_log_entry`
fiel in Kombination mit `test_wall_budget_gain_prioritization.py` aus, einzeln aber nicht.

## Ursache (Root Cause)

`_execute_pipeline()` in `unified_restorer_v3.py` ruft `get_perceptual_validator()` auf
und setzt den **Perceptual Anchor** (`_prv.set_anchor()`). Der `PerceptualReferenceValidator`
ist ein globaler Singleton (`_validator_instance`).

Wenn der wall_budget-Test `_execute_pipeline()` aufruft, wird der Anchor mit anderem
Audio gesetzt. Der PMGG-Test ruft dann `check_phase()` auf, das ein **PSS-Gate**
(Perceptual Similarity Score, §v10.17) nutzt. Das PSS-Gate validiert gegen den
**falschen Anchor** → `pss_rejected` statt `best_effort`.

## Kausalkette

```
wall_budget-Test → _execute_pipeline() → set_anchor(anderer Audio)
  → PerceptualValidator._anchor modifiziert
  → PMGG-Test → check_phase() → PSS-Gate → validate(audio, wrong_anchor)
  → pss_rejected (statt best_effort)
```

## Lösung

1. **`_measure_fn` injizierbar** in `PerPhaseMusicalGoalsGate` (7 `_measure_quick`-Aufrufe)
2. **`conftest.py`** (Root + `tests/normative/`) setzt `_validator_instance = None`
3. **PMGG-Test** nutzt `gate._measure_fn = mock` statt `patch()`

## Lektionen

1. **Globale Singletons in Gates** sind die Hauptquelle von Kombinations-Flaky-Tests
2. **`_execute_pipeline()`** modifiziert mindestens 3 globale Singletons — jedes
   Test das es aufruft, polluiert nachfolgende Tests
3. **Binary Search über Test-Dateien** ist der effizienteste Weg um Polluter zu finden
4. **`patch()` reicht nicht** wenn der Gate-State bereits durch vorherige Tests
   modifiziert wurde — injizierbare Parameter sind robuster

## Verwandte Regeln

- **N16** (Kombinations-Flaky): `tests.instructions.md`
- **V60** (Cache-Mutationsschutz): `VERBOTEN.md`
- **§V8** (Song-Isolation): Alle Stateful-Module pro Song zurücksetzen
