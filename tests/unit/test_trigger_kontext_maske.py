"""Trigger-Kontext-Maske (Tier-1-Welle D-K3-167, Mechanismus 1) — Vertragstests.

Pinnt die Fail-closed-Semantik (§V6 (copilot-instructions.md)): ohne Scan keine
Freeze-Wirkung; sauberer Titel ⇒ vollständiger Freeze (R-1); unlesbare Zone ⇒
kein Freeze; nur hörbare Zonen triggern. Rein + deterministisch
(§G5 (copilot-instructions.md)).
"""

import numpy as np

from backend.core.dsp.trigger_kontext_maske import trigger_kontext_maske


class _Zone:
    def __init__(self, start_s, end_s, defect_type, severity=0.5):
        self.start_s = start_s
        self.end_s = end_s
        self.defect_type = defect_type
        self.severity = severity


def test_kein_scan_kein_freeze():
    m = trigger_kontext_maske(None, 48000, 48000)
    assert m.dtype == bool and m.all()


def test_sauberer_titel_voll_freeze():
    m = trigger_kontext_maske([], 48000, 48000)
    assert not m.any()


def test_zonen_mit_rand():
    # 1-s-Zone bei 2–3 s, Rand 0,25 s ⇒ 1,75–3,25 s
    m = trigger_kontext_maske([_Zone(2.0, 3.0, "clipping")], 480000, 48000)
    assert m[int(1.5 * 48000)] == np.False_  # außerhalb Zone + Rand
    assert m[int(2.0 * 48000)] == np.True_
    assert m[int(3.1 * 48000)] == np.True_  # im Rand
    assert m[int(3.4 * 48000)] == np.False_
    assert int(m.sum()) == 72000  # 1,5 s × 48000


def test_rand_geklemmt():
    m = trigger_kontext_maske([_Zone(-1.0, 0.1, "clipping")], 48000, 48000)
    assert m[0] == np.True_
    assert m[40000] == np.False_


def test_nur_hoerbare_triggern():
    zonen = [_Zone(2.0, 3.0, "wow", 0.9), _Zone(5.0, 6.0, "hum", 0.4)]
    m = trigger_kontext_maske(zonen, 480000, 48000, nur_hoerbare={"wow": True, "hum": False})
    assert m[int(2.5 * 48000)] == np.True_
    assert m[int(5.5 * 48000)] == np.False_  # hum nicht hörbar ⇒ Freeze


def test_alle_unhoerbar_voll_freeze():
    m = trigger_kontext_maske([_Zone(2.0, 3.0, "hum")], 480000, 48000, nur_hoerbare={"hum": False})
    assert not m.any()


def test_unlesbare_zone_kein_freeze():
    m = trigger_kontext_maske([object()], 48000, 48000)
    assert m.all()


def test_determinismus():
    zonen = [_Zone(1.0, 2.0, "clipping"), _Zone(4.0, 5.0, "dropout")]
    a = trigger_kontext_maske(zonen, 480000, 48000)
    b = trigger_kontext_maske(zonen, 480000, 48000)
    assert np.array_equal(a, b)
