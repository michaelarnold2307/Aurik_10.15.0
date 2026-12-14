"""Regression tests für den fail-closed Security Guard (kostenlos, ohne Snyk-Pflicht).

Vertrag von `scripts/snyk_guard.py` (2026-12-14, User-Entscheid „kein bezahltes
Snyk"): Pflicht-Scanner sind pip-audit (Python) und npm audit (Frontend);
Snyk ist optionaler Bonus (nur bei CLI + SNYK_TOKEN). Schwachstellen ODER
Scan-Fehler eines Pflicht-Scanners → Exit 1 (fail-closed, §V6 (copilot-instructions.md));
fehlendes Lockfile beim Frontend ist ein neutraler Skip. Der Guard schreibt nie
selbst Dateien.
"""

from scripts import snyk_guard


def test_sauber_alles_gruen(monkeypatch, capsys, tmp_path) -> None:
    calls = []

    def fake_run(command, cwd=None):
        calls.append(command)
        return 0, "ok"

    monkeypatch.setattr(snyk_guard, "run", fake_run)
    monkeypatch.chdir(tmp_path)
    # tmp_path hat keine Requirements/Lockfiles → nur npm-Skip relevant
    assert snyk_guard.main() == 0
    out = capsys.readouterr().out
    assert "pip-audit" in out
    assert "npm-audit" in out


def test_pip_audit_schwachstelle_blockiert(monkeypatch, capsys, tmp_path) -> None:
    calls = []

    def fake_run(command, cwd=None):
        calls.append(command)
        if "pip_audit" in command:
            return 1, "Found 3 known vulnerabilities"
        return 0, "ok"

    monkeypatch.setattr(snyk_guard, "run", fake_run)
    monkeypatch.chdir(tmp_path)
    assert snyk_guard.main() == 1
    assert "Commit blockiert" in capsys.readouterr().out


def test_npm_audit_schwachstelle_blockiert(monkeypatch, capsys, tmp_path) -> None:
    calls = []

    def fake_run(command, cwd=None):
        calls.append(command)
        if command[0] == "npm":
            return 1, "2 high severity vulnerabilities"
        return 0, "ok"

    monkeypatch.setattr(snyk_guard, "run", fake_run)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs" / "package-lock.json").write_text("{}", encoding="utf-8")
    assert snyk_guard.main() == 1
    assert "Commit blockiert" in capsys.readouterr().out


def test_scan_fehler_fail_closed(monkeypatch, capsys, tmp_path) -> None:
    def fake_run(command, cwd=None):
        if "pip_audit" in command:
            return 2, "network error"
        return 0, "ok"

    monkeypatch.setattr(snyk_guard, "run", fake_run)
    monkeypatch.chdir(tmp_path)
    assert snyk_guard.main() == 1
    assert "Commit blockiert" in capsys.readouterr().out


def test_snyk_ohne_token_neutral(monkeypatch, capsys, tmp_path) -> None:
    monkeypatch.delenv("SNYK_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)
    assert snyk_guard._snyk_optional(tmp_path) == 0
    assert "uebersprungen" in capsys.readouterr().out
