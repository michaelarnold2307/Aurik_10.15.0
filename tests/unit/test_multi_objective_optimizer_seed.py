"""Pins §P1-Seed-Fix (2026-12-25, Tiefenanalyse 2026-12-24: unseeded random).

Der MultiObjectiveOptimizer nutzte das globale `random`-Modul ohne Seed —
Ergebnisse waren nicht reproduzierbar (§G5 (copilot-instructions.md)).
"""

from __future__ import annotations

import pytest

from backend.core.multi_objective_optimizer import MultiObjectiveOptimizer


def _evaluate(strengths: dict) -> dict[str, float]:
    return {"score": float(0.5 * strengths.get("ph1", 0.0) + 0.3 * strengths.get("ph2", 0.0))}


def test_same_seed_reproducible() -> None:
    o1 = MultiObjectiveOptimizer(population_size=8, generations=3, seed=42)
    o2 = MultiObjectiveOptimizer(population_size=8, generations=3, seed=42)
    r1 = o1.optimize(["ph1", "ph2"], _evaluate)
    r2 = o2.optimize(["ph1", "ph2"], _evaluate)
    assert r1.best_strengths == r2.best_strengths
    assert r1.fitness_history == r2.fitness_history


def test_different_seed_differs() -> None:
    o1 = MultiObjectiveOptimizer(population_size=8, generations=3, seed=1)
    o2 = MultiObjectiveOptimizer(population_size=8, generations=3, seed=2)
    r1 = o1.optimize(["ph1", "ph2"], _evaluate)
    r2 = o2.optimize(["ph1", "ph2"], _evaluate)
    assert r1.best_strengths != r2.best_strengths


def test_default_seed_is_fixed() -> None:
    o1 = MultiObjectiveOptimizer(population_size=8, generations=3)
    o2 = MultiObjectiveOptimizer(population_size=8, generations=3)
    r1 = o1.optimize(["ph1", "ph2"], _evaluate)
    r2 = o2.optimize(["ph1", "ph2"], _evaluate)
    assert r1.best_strengths == r2.best_strengths


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
