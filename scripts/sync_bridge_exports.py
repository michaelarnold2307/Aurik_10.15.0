#!/usr/bin/env python3
"""scripts/sync_bridge_exports.py — Bridge-Re-Export-Sync (§V4 (copilot-instructions.md), 2026-12-29).

Prüft ob alle Namen die aus `backend.api.bridge*` in Aurik10/, scripts/ und
tests/ importiert werden, auch als Re-Export in `backend/api/bridge.py`
existieren. Fehlende Re-Exports werden automatisch ergänzt.

Aufruf:
    python scripts/sync_bridge_exports.py --check   # nur prüfen (Exit 1 bei Fehlern)
    python scripts/sync_bridge_exports.py --fix     # Re-Exports ergänzen
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIDGE = ROOT / "backend" / "api" / "bridge.py"
SCAN_DIRS = ["Aurik10", "scripts", "tests"]
SKIP_PREFIXES = ("test_", "_", "backend.", "plugins.")


def _get_bridge_names() -> set[str]:
    """Alle Top-Level-Namen in bridge.py (inkl. Importe)."""
    src = BRIDGE.read_text(encoding="utf-8")
    names: set[str] = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[-1])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
    return names


def _get_bridge_imports() -> list[tuple[Path, int, str]]:
    """Alle Importe von backend.api.bridge* in den Scan-Verzeichnissen."""
    imports: list[tuple[Path, int, str]] = []
    for scan_dir in SCAN_DIRS:
        base = ROOT / scan_dir
        if not base.is_dir():
            continue
        for py in base.rglob("*.py"):
            if any(py.name.startswith(p) for p in SKIP_PREFIXES):
                continue
            try:
                src = py.read_text(encoding="utf-8")
                tree = ast.parse(src)
            except (SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module and "bridge" in node.module:
                    if node.module.startswith("backend.api.bridge") or node.module.startswith(".bridge"):
                        for alias in node.names:
                            name = alias.asname or alias.name
                            if name and not name.startswith("_"):
                                imports.append((py, node.lineno, name))
    return imports


def main() -> int:
    fix = "--fix" in sys.argv
    bridge_names = _get_bridge_names()
    imports = _get_bridge_imports()

    missing: dict[str, list[tuple[Path, int]]] = {}
    for py, line, name in imports:
        if name not in bridge_names:
            missing.setdefault(name, []).append((py, line))

    if not missing:
        print(f"Bridge-Sync: {len(imports)} Importe geprüft — keine fehlenden Re-Exports.")
        return 0

    print(f"Bridge-Sync: {len(missing)} fehlende Re-Exports gefunden:")
    for name, locations in sorted(missing.items()):
        locs = ", ".join(f"{p.relative_to(ROOT)}:{l}" for p, l in locations[:3])
        print(f"  {name} (importiert in: {locs})")

    if fix:
        src = BRIDGE.read_text(encoding="utf-8")
        lines = src.split("\n")
        # Finde den letzten Import-Block
        insert_idx = len(lines)
        for i, l in enumerate(lines):
            if l.startswith("from ") and "import" in l:
                insert_idx = i + 1
        # Ergänze fehlende Namen als Re-Export
        for name in sorted(missing):
            # Prüfe ob der Name in einem Sub-Modul existiert
            for sub in [
                "bridge_audio",
                "bridge_cache",
                "bridge_core",
                "bridge_infrastructure",
                "bridge_pipeline",
                "bridge_quality",
                "bridge_export",
            ]:
                sub_path = ROOT / "backend" / "api" / f"{sub}.py"
                if sub_path.is_file():
                    sub_src = sub_path.read_text(encoding="utf-8")
                    if re.search(rf"(?:def|class)\s+{re.escape(name)}\b", sub_src):
                        lines.insert(insert_idx, f"    {name},  # auto-sync")
                        insert_idx += 1
                        print(f"  → {name} aus {sub} als Re-Export ergänzt")
                        break
        BRIDGE.write_text("\n".join(lines), encoding="utf-8")
        print(f"Bridge-Sync: {len(missing)} Re-Exports ergänzt.")
        return 0

    print("Bridge-Sync: --fix ausführen um Re-Exports zu ergänzen.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
