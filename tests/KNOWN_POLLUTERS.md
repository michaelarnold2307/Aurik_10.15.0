# Bekannte Test-Polluter (Shared-State-Pollution)

**Zweck:** Dokumentiert Tests die andere Tests durch globale State-Modifikation
polluieren. Bei neuen Flaky-Tests hier zuerst nachschauen.

## Polluter-Lexikon

| Polluter-Test | Pollution-Mechanismus | Betroffene Tests | Fix-Status |
|---|---|---|---|
| `test_wall_budget_gain_prioritization.py::test_execute_pipeline_skips_phase_when_budget_helper_requests_passthrough` | `_execute_pipeline()` → `get_perceptual_validator()` → `set_anchor()` modifiziert `PerceptualReferenceValidator._validator_instance` | `test_pmgg_best_effort_transparency.py` (alle) | ✅ Behoben (conftest.py Reset) |
| `test_wall_budget_gain_prioritization.py` (alle Tests) | `monkeypatch.setattr(uv3, "_restorer_singleton", ...)` + `reset_song_budget_state()` | PMGG, Budget-bezogene Tests | ✅ Behoben (conftest.py Reset) |
| `_execute_pipeline()` (generell) | Modifiziert mindestens 3 Singletons: `PerPhaseMusicalGoalsGate._instance`, `PerceptualReferenceValidator._validator_instance`, `UnifiedRestorerV3._restorer_singleton` | Alle Tests die nach `_execute_pipeline()`-Aufrufen laufen | ✅ Behoben (Root conftest.py) |

## Diagnose-Verfahren

1. **Test isoliert laufen lassen:** `pytest tests/path/to/test.py::test_name -x`
   - Wenn er besteht: Polluter-Suche beginnen
   - Wenn er fehlschlägt: echter Bug, kein Polluter

2. **Binary Search über Test-Dateien:**
   - Erste Hälfte der Dateien + betroffenen Test → OK?
   - Zweite Hälfte → OK?
   - Polluter-Datei eingrenzen (einzelne Tests)

3. **Polluter-Mechanismus identifizieren:**
   - `grep -n "singleton\|_instance\|global\|_cache" test_file.py`
   - Prüfe ob `_execute_pipeline()`, `get_phase_gate()`, `get_perceptual_validator()` aufgerufen wird

4. **Fix:**
   - `conftest.py` mit `autouse=True` Fixture die den State zurücksetzt
   - Oder: Injizierbare Parameter statt globale Funktionen (`_measure_fn`)

## Verwandte Dokumentation

- **ADR-001:** PMGG-Flaky Root-Cause (`docs/adr/adr-001-pmgg-flaky-perceptual-validator.md`)
- **N16:** Kombinations-Flaky Regel (`.github/instructions/tests.instructions.md`)
- **§V8:** Song-Isolation (`.github/copilot-instructions.md`)
