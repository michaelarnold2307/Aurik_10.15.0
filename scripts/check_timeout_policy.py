#!/usr/bin/env python3
"""scripts/check_timeout_policy.py — Timeout-Policy Enforcement (N13, 2026-12-29).

Prüft ob Tests explizite Timeouts haben die der Policy entsprechen:
- Unit-Tests: timeout(60) minimum
- Integrations-Tests: timeout(300) minimum
- E2E-Tests: timeout(600) minimum

Aufruf:
    python scripts/check_timeout_policy.py          # prüfen (Exit 1 bei Verstoß)
    python scripts/check_timeout_policy.py --warn   # nur warnen
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_DIRS = ["tests/unit", "tests/integration", "tests/e2e", "tests/normative"]
MIN_TIMEOUTS = {"unit": 60, "integration": 300, "e2e": 600, "normative": 60}


def _get_test_timeout(file_path: Path) -> int | None:
    """Extrahiert den Timeout-Wert aus @pytest.mark.timeout(N) Dekoratoren."""
    try:
        src = file_path.read_text(encoding="utf-8")
        tree = ast.parse(src)
    except (SyntaxError, UnicodeDecodeError):
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            for deco in node.decorator_list:
                if isinstance(deco, ast.Call):
                    if hasattr(deco.func, "attr") and deco.func.attr == "timeout":
                        if deco.args:
                            try:
                                return int(ast.literal_eval(deco.args[0]))
                            except (ValueError, TypeError):
                                pass
    return None


def _get_test_category(file_path: Path) -> str:
    """Bestimmt die Test-Kategorie basierend auf dem Verzeichnis."""
    rel = file_path.relative_to(ROOT)
    if "unit" in rel.parts:
        return "unit"
    if "integration" in rel.parts:
        return "integration"
    if "e2e" in rel.parts:
        return "e2e"
    return "normative"


def main() -> int:
    warn_only = "--warn" in sys.argv
    violations: list[str] = []
    checked = 0

    for test_dir in TEST_DIRS:
        base = ROOT / test_dir
        if not base.is_dir():
            continue
        for py in base.rglob("test_*.py"):
            timeout = _get_test_timeout(py)
            category = _get_test_category(py)
            min_timeout = MIN_TIMEOUTS.get(category, 60)
            checked += 1

            if timeout is None:
                msg = f"{py.relative_to(ROOT)}: kein @pytest.mark.timeout (Policy: {min_timeout}s)"
                if warn_only:
                    print(f"WARNUNG: {msg}")
                else:
                    violations.append(msg)
            elif timeout < min_timeout:
                msg = f"{py.relative_to(ROOT)}: timeout({timeout}) < Policy ({min_timeout}s)"
                if warn_only:
                    print(f"WARNUNG: {msg}")
                else:
                    violations.append(msg)

    if violations:
        print(f"Timeout-Policy: {len(violations)} Verstöße (N13):")
        for v in violations[:10]:
            print(f"  {v}")
        if len(violations) > 10:
            print(f"  ... und {len(violations) - 10} weitere")
        return 1

    print(f"Timeout-Policy: {checked} Tests geprüft — keine Verstöße.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
