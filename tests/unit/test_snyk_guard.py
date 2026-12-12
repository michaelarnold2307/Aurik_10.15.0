"""Regression tests for the fail-closed Snyk dependency guard.

Vertrag von `scripts/snyk_guard.py` (main, 2026-12): `snyk test --all-projects`;
sauber → Exit 0; Schwachstellen → automatischer `snyk fix`-Versuch, aber selbst
nach erfolgreicher Reparatur Exit 1 (Reparaturen müssen menschlich geprüft,
gestaged und der Commit erneut ausgeführt werden); Scan-/Auth-Fehler → Exit 1
(fail-closed). Der Guard schreibt nie selbst Dateien.
"""

from scripts import snyk_guard


def test_clean_scan_passes(monkeypatch, capsys) -> None:
    calls = []

    def fake_run(command, cwd=None):
        calls.append((command, cwd))
        return 0, "No vulnerabilities found"

    monkeypatch.setattr(snyk_guard, "run", fake_run)

    assert snyk_guard.main() == 0
    assert len(calls) == 1
    assert calls[0][0] == ["snyk", "test", "--all-projects"]
    assert "Keine Schwachstellen erkannt." in capsys.readouterr().out


def test_vulnerabilities_fix_fehler_blockiert(monkeypatch, capsys) -> None:
    """Schwachstellen + fehlgeschlagener Fix → Exit 1, kein Retest-Sturm."""
    calls = []

    def fake_run(command, cwd=None):
        calls.append(command)
        return (1, "fix failed") if command == ["snyk", "fix"] else (1, "Vulnerabilities found")

    monkeypatch.setattr(snyk_guard, "run", fake_run)

    assert snyk_guard.main() == 1
    assert list(calls) == [["snyk", "test", "--all-projects"], ["snyk", "fix"]]
    assert "Commit blockiert" in capsys.readouterr().out


def test_vulnerabilities_fix_erfolg_bleibt_manuell(monkeypatch, capsys) -> None:
    """Selbst erfolgreicher Fix blockiert den Commit (menschliche Prüfung nötig)."""
    calls = []

    def fake_run(command, cwd=None):
        calls.append(command)
        if command == ["snyk", "fix"]:
            return 0, "fixed"
        return (1, "Vulnerabilities found") if len(calls) == 1 else (0, "clean")

    monkeypatch.setattr(snyk_guard, "run", fake_run)

    assert snyk_guard.main() == 1
    assert len(calls) == 3  # test → fix → retest, danach manuelle Freigabe-Pflicht
    assert "Reparaturen pruefen" in capsys.readouterr().out


def test_scan_fehler_fail_closed(monkeypatch, capsys) -> None:
    calls = []

    def fake_run(command, cwd=None):
        calls.append(command)
        return 2, "SNYK-0005 Authentication error"

    monkeypatch.setattr(snyk_guard, "run", fake_run)

    assert snyk_guard.main() == 1
    assert len(calls) == 1
    assert "Commit blockiert" in capsys.readouterr().out
