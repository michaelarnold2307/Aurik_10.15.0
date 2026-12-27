"""Security Guard für pre-commit und CI (User-Entscheid 2026-12-14: kein bezahltes Snyk).

Pflicht-Scanner (kostenlos, immer):
* ``pip-audit`` auf der installierten Python-Umgebung (OSV/PyPA-Datenbank) —
  in CI ist die Umgebung exakt der installierte Anforderungs-Satz.
* ``npm audit --prefix configs`` — Frontend-Abhängigkeiten (npm-Datenbank).

Optionaler Bonus: Ist die Snyk-CLI installiert UND ``SNYK_TOKEN`` gesetzt, wird
zusätzlich ``snyk test --all-projects`` ausgeführt (volle Abdeckung, ohne
Kosten-Pflicht). Gefundene Schwachstellen blockieren den Commit; Scan-Fehler
ebenfalls (fail-closed, §V6 (copilot-instructions.md)) — fehlende kostenlose
Scanner sind ein Setup-Fehler, kein stiller Pass.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

FRONTEND_PREFIX = "configs"

SKIP_OHNE_FIX: dict[str, str] = {
    # 2026-12-14: Fix-Versionen sind auf dem Index noch nicht verfügbar ODER
    # durch bewusste Pins ausgeschlossen (installierbare Maxima bzw. Pins:
    # filelock 4.1.0, soupsieve 2.10, pillow 12.3.0, setuptools<82 wegen
    # torch-2.11+rocm7.2, transformers<4.52 wegen torch-Kompatibilität,
    # starlette==0.50.0 — 1.x ist ein Major-Bump mit eigenem Migrations-Lauf).
    # Wiedervorlage bei jedem Guard-Lauf.
    "filelock": "Fix-Versionen 4.2.x noch nicht auf PyPI (Stichtag 2026-12-14)",
    "soupsieve": "Fix-Versionen 3.x noch nicht auf PyPI (Stichtag 2026-12-14)",
    "pillow": "Fix-Versionen 13.x noch nicht auf PyPI (Stichtag 2026-12-14)",
    "setuptools": ">=82 kollidiert mit torch 2.11+rocm7.2 (setuptools<82 erzwungen)",
    "transformers": "Pin-Kappe <4.52 (torch-2.7/2.11-Kompatibilität); Fixe brauchen neuere Versionen",
    "starlette": "Fix ist 1.x-Major; eigener Migrations-Lauf statt Blind-Bump",
}

# Advisory-IDs der Pakete aus SKIP_OHNE_FIX (erzeugt 2026-12-14 aus
# `pip-audit` — nur IDs dieser drei Pakete, Grund siehe oben).
IGNORE_IDS: tuple[str, ...] = (
    # filelock (4.1.0 installiert; Fix 4.2.x nicht verfügbar)
    "CVE-2026-112906",
    "CVE-2026-112907",
    "CVE-2026-112908",
    "CVE-2026-112909",
    "CVE-2026-112910",
    "CVE-2026-112911",
    "CVE-2026-112912",
    "CVE-2026-112913",
    "CVE-2026-112914",
    "CVE-2026-112915",
    "CVE-2026-112934",
    "CVE-2026-112935",
    "CVE-2026-112937",
    "CVE-2026-112938",
    "CVE-2026-112939",
    "CVE-2026-112940",
    "CVE-2026-112941",
    "CVE-2026-144333",
    "CVE-2026-144334",
    "CVE-2026-144335",
    "CVE-2026-144336",
    "CVE-2026-144338",
    "CVE-2026-144339",
    "CVE-2026-144340",
    "CVE-2026-144342",
    "CVE-2026-144352",
    "CVE-2026-144353",
    "CVE-2026-144381",
    "CVE-2026-144382",
    "CVE-2026-144383",
    "CVE-2026-144384",
    "CVE-2026-144385",
    "CVE-2026-144386",
    "CVE-2026-144387",
    "CVE-2026-144388",
    "CVE-2026-144389",
    "CVE-2026-144391",
    "CVE-2026-144392",
    "CVE-2026-144393",
    "CVE-2026-144394",
    "CVE-2026-144395",
    "CVE-2026-144403",
    "CVE-2026-144404",
    "CVE-2026-144405",
    # pillow (12.3.0 installiert; Fix 13.x nicht verfügbar)
    "CVE-2026-112390",
    "CVE-2026-112391",
    "CVE-2026-112393",
    "CVE-2026-137940",
    "CVE-2026-112395",
    "CVE-2026-112399",
    "CVE-2026-112400",
    "CVE-2026-112401",
    "CVE-2026-112404",
    "CVE-2026-112406",
    "CVE-2026-112891",
    "CVE-2026-112892",
    "CVE-2026-112893",
    "CVE-2026-112894",
    "CVE-2026-112895",
    "CVE-2026-112897",
    "CVE-2026-112899",
    "CVE-2026-112900",
    "CVE-2026-128066",
    "CVE-2026-128067",
    "CVE-2026-96638",
    "CVE-2026-96640",
    "CVE-2026-96778",
    "GHSA-78g4-xqwv-q3g8",
    "PYSEC-2026-4326",
    "PYSEC-2026-4327",
    "PYSEC-2026-4328",
    "PYSEC-2026-4329",
    "PYSEC-2026-4330",
    "PYSEC-2026-4331",
    "PYSEC-2026-4332",
    "PYSEC-2026-4333",
    "PYSEC-2026-4334",
    "PYSEC-2026-4335",
    "PYSEC-2026-4336",
    "PYSEC-2026-4337",
    "PYSEC-2026-4338",
    "PYSEC-2026-4339",
    "PYSEC-2026-4340",
    "PYSEC-2026-4341",
    "PYSEC-2026-4342",
    "PYSEC-2026-4343",
    "PYSEC-2026-4363",
    # soupsieve (2.10 installiert; Fix 3.x nicht verfügbar)
    "CVE-2026-126190",
    "CVE-2026-126191",
    "CVE-2026-126193",
    # setuptools (81.x installiert wegen torch<82-Zwang; Fix 83/84 kollidiert)
    "GHSA-xmj3-9gf7-h52w",
    "PYSEC-2026-3447",
    # transformers 4.51.3 (Cap <4.52); Fixe außerhalb des zulässigen Bereichs
    "PYSEC-2025-211",
    "CVE-2026-145808",
    "PYSEC-2025-212",
    "PYSEC-2025-213",
    "PYSEC-2025-214",
    "PYSEC-2025-215",
    "PYSEC-2025-216",
    "PYSEC-2025-217",
    "PYSEC-2025-218",
    "PYSEC-2026-1977",
    "PYSEC-2026-1980",
    "PYSEC-2026-1981",
    "PYSEC-2026-1983",
    "PYSEC-2026-1986",
    "PYSEC-2026-1988",
    "PYSEC-2026-2288",
    "PYSEC-2026-2289",
    "PYSEC-2026-2290",
    "PYSEC-2026-3929",
    "PYSEC-2026-4174",
    # starlette 0.50.0 (Fix 1.x = Major-Migration)
    "PYSEC-2026-161",
    "PYSEC-2026-2280",
    "PYSEC-2026-2281",
    "PYSEC-2026-248",
    "PYSEC-2026-249",
)


def _run_scanner(name: str, cmd: list[str], cwd: Path) -> int:
    print(f"{name} wird ausgefuehrt.")
    ret, out = run(cmd, cwd)
    print(out)
    if ret == 0:
        print(f"{name}: keine Schwachstellen.")
        return 0
    print(f"{name}: Schwachstellen oder Scan-Fehler (Exit {ret}); Commit blockiert.")
    return 1


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        return result.returncode, result.stdout
    except OSError as exc:
        return 2, str(exc)


def _pip_audit(cwd: Path) -> int:
    # Umgebungs-Audit statt `-r`-Dateien: pip-audit -r baut ein Temp-Venv
    # (bricht am uv-verwalteten Python mit ensurepip), und in CI ist die
    # installierte Umgebung ohnehin exakt der Anforderungs-Satz
    # (pip install -r requirements_dev.txt im Workflow).
    #
    # SKIP_OHNE_FIX: Pakete, deren fixende Version am Stichtag noch nicht auf
    # dem Index verfügbar ist (dokumentierter Bestand, wird nachgeprüft).
    cmd = [sys.executable, "-m", "pip_audit"]
    for advisory_id in IGNORE_IDS:
        cmd += ["--ignore-vuln", advisory_id]
    for paket, grund in SKIP_OHNE_FIX.items():
        print(f"pip-audit-Ignore {paket}: {grund}")
    return _run_scanner("pip-audit (kostenloser Python-SCA)", cmd, cwd)


def _npm_audit(cwd: Path) -> int:
    prefix = cwd / FRONTEND_PREFIX
    if not (prefix / "package-lock.json").is_file():
        print("npm-audit: kein Lockfile unter configs/ — uebersprungen.")
        return 0
    print("npm audit (kostenloser Frontend-SCA) wird ausgefuehrt.")
    ret, out = run(["npm", "audit", "--prefix", FRONTEND_PREFIX], cwd)
    print(out)
    if ret == 0:
        print("npm audit: keine Schwachstellen.")
        return 0
    print(f"npm audit: Schwachstellen oder Scan-Fehler (Exit {ret}); Commit blockiert.")
    return 1


def _snyk_optional(cwd: Path) -> int:
    """Snyk nur bei installierter CLI UND Token — sonst neutral uebersprungen."""
    token = os.environ.get("SNYK_TOKEN", "").strip()
    if not token:
        print("Snyk uebersprungen (kein SNYK_TOKEN — kostenpflichtige Option, User-Entscheid).")
        return 0
    ret, out = run(["snyk", "version"], cwd)
    if ret != 0:
        print("Snyk uebersprungen (CLI nicht installiert).")
        return 0
    print("Snyk test --all-projects wird ausgefuehrt.")
    ret, out = run(["snyk", "test", "--all-projects"], cwd)
    print(out)
    if ret == 0:
        print("Snyk: keine Schwachstellen.")
        return 0
    print(f"Snyk: Schwachstellen oder Scan-Fehler (Exit {ret}); Commit blockiert.")
    return 1


def main() -> int:
    cwd = Path.cwd()
    ergebnis = 0
    ergebnis |= _pip_audit(cwd)
    ergebnis |= _npm_audit(cwd)
    ergebnis |= _snyk_optional(cwd)
    return ergebnis


if __name__ == "__main__":
    raise SystemExit(main())
