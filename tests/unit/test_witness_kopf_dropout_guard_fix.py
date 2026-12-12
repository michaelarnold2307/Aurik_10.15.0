"""Unit-Tests: ANT-A-Feinjustierung der Dropout-Witness-Köpfe (W4 2026-12-12).

Modellfreie, deterministische Korrekturen in den Produktions-DSP-Modulen
`witness_kopf_dropouts` / `witness_kopf_dropout_oxide` /
`witness_kopf_tape_splice_artifact` (Behandlungs-Pfad der ANT-A-Zeile
Dropout-/Riss-Reparatur, WETTBEWERBS_PARITAET.md Z. 76):

1. `_maske_auslauf_fade` — weiche Auslauf-Kante an Trigger-Regionen-Enden
   (§III (copilot-instructions.md) 6 dB/200 ms Soft-Knee; die Trigger-Schleife
   fadet nur Fenster-ANFÄNGE ein, isolierte Regionen endeten hart → Click-Risiko).
2. `_never_worsen_guard` — Never-worsen auf der TRIGGER-Fenster-Domäne statt
   über ALLE Fenster gemittelt (Verdünnungs-Bias: lokale Reparaturen wurden
   um den Faktor Trigger-Anteil verdünnt und abgelehnt → Unter-Reparatur).

CPU-trivial (1-s-Masken aus float32), keine Modelle, keine GPU, deterministisch.
"""

import inspect

import numpy as np
import pytest

from backend.core.dsp import (
    witness_kopf_dropout_oxide as wk_oxide,
)
from backend.core.dsp import (
    witness_kopf_dropouts as wk_dropouts,
)
from backend.core.dsp import (
    witness_kopf_tape_splice_artifact as wk_splice,
)

_MODULE = [wk_dropouts, wk_oxide, wk_splice]
_IDS = ["dropouts", "dropout_oxide", "tape_splice"]

_FADE = 8820  # 200 ms @ 44,1 kHz (§III (copilot-instructions.md))


class TestAuslaufFade:
    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_isolierte_region_erhaelt_weiche_endkante(self, mod):
        """Harte 1→0-Kante wird durch einen gespiegelten Hann-Auslauf ersetzt."""
        n = 44100
        maske = np.zeros(n, dtype=np.float32)
        maske[4410:30870] = 1.0  # Region endet bei 30870 < n
        aus = mod._maske_auslauf_fade(maske, _FADE)
        # Auslauf beginnt bei re − fade mit ≈1.0 und endet bei re mit ≈0
        assert abs(aus[30870 - _FADE] - 1.0) < 1e-5
        assert aus[30869] < 1e-3
        # Region-Inneres bleibt unverändert
        assert aus[20000] == 1.0
        assert np.isfinite(aus).all()
        assert aus.dtype == np.float32

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_signalende_bleibt_unveraendert_gate_paritaet(self, mod):
        """Regionen, die exakt am Signal-Ende enden (k398-1-s-Gate), bleiben bit-identisch."""
        maske = np.ones(44100, dtype=np.float32)
        aus = mod._maske_auslauf_fade(maske, _FADE)
        np.testing.assert_array_equal(aus, maske)

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_ueberlappende_fenster_erhalten_eine_gemeinsame_endkante(self, mod):
        """Zwei überlappende Trigger-Fenster → gemeinsamer Auslauf, keine Kerbe innen."""
        n = 88200
        maske = np.zeros(n, dtype=np.float32)
        maske[0:44100] = 1.0
        maske[22050:66150] = 1.0
        aus = mod._maske_auslauf_fade(maske, _FADE)
        assert aus[30000] == 1.0  # innere Naht unverändert
        assert abs(aus[66150 - _FADE] - 1.0) < 1e-5  # gemeinsame Endkante rampt ab
        assert aus[66149] < 1e-3

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_kurze_region_bleibt_unveraendert(self, mod):
        """Regionen kürzer als die Fade-Länge werden nicht kollabiert."""
        maske = np.zeros(44100, dtype=np.float32)
        maske[1000:2000] = 1.0
        aus = mod._maske_auslauf_fade(maske, _FADE)
        np.testing.assert_array_equal(aus, maske)

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_fade_ist_deterministisch(self, mod):
        maske = np.zeros(44100, dtype=np.float32)
        maske[4410:30870] = 1.0
        a = mod._maske_auslauf_fade(maske, _FADE)
        b = mod._maske_auslauf_fade(maske, _FADE)
        np.testing.assert_array_equal(a, b)


class TestNeverWorsenGuard:
    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_ein_fenster_strikter_gewinn_akzeptiert(self, mod):
        ok, pin, pout = mod._never_worsen_guard([0.9], [0.3], [0], 0.02)
        assert ok
        assert abs(pin - 0.9) < 1e-9
        assert abs(pout - 0.3) < 1e-9

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_ein_fenster_ohne_gewinn_abgelehnt(self, mod):
        ok, _, _ = mod._never_worsen_guard([0.9], [0.9], [0], 0.02)
        assert not ok

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_gate_paritaet_ein_fenster_identisch_zur_alten_semantik(self, mod):
        """k398-Gate misst 1-s-Fenster: Trigger-Domäne == alte Ganzsignal-Semantik."""
        p_in, p_out, margin = 0.9, 0.3, 0.02
        alt = p_out <= p_in - margin
        neu, _, _ = mod._never_worsen_guard([p_in], [p_out], [0], margin)
        assert neu == alt

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_verduennungs_bias_entfernt_unter_reparierendes_fenster_akzeptiert(self, mod):
        """1 Defekt-Fenster (0,9→0,3) + 40 Clean-Fenster (0,30): die alte
        Ganzsignal-Mittelung verwirft (Verdünnung unter die Marge), die
        Trigger-Domäne akzeptiert."""
        p_in_werte = [0.9] + [0.3] * 40
        p_out_werte = [0.3] + [0.3] * 40  # Kandidat außerhalb der Maske bit-identisch
        alt_pin = float(np.mean(p_in_werte))
        alt_pout = float(np.mean(p_out_werte))
        assert alt_pout > alt_pin - 0.02  # alte Semantik lehnt ab (Befund Unter-Reparatur)
        ok, pin, pout = mod._never_worsen_guard(p_in_werte, p_out_werte, [0], 0.02)
        assert ok
        assert abs(pin - 0.9) < 1e-9
        assert abs(pout - 0.3) < 1e-9

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_trigger_ohne_gewinn_abgelehnt_auch_bei_verduennung(self, mod):
        """Never-worsen bleibt strikt: Trigger-Fenster ohne Gewinn → Ablehnung."""
        p_in_werte = [0.9] + [0.3] * 9
        p_out_werte = [0.89] + [0.3] * 9  # nur −0.01 Gewinn < Margin 0.02
        ok, _, _ = mod._never_worsen_guard(p_in_werte, p_out_werte, [0], 0.02)
        assert not ok

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_leere_oder_ungueltige_indizes_fail_closed(self, mod):
        assert not mod._never_worsen_guard([0.9], [0.3], [], 0.02)[0]
        assert not mod._never_worsen_guard([0.9], [0.3], [7], 0.02)[0]

    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_mehrere_trigger_fenster_gemittelt(self, mod):
        p_in = [0.9, 0.8, 0.3, 0.3]
        p_out = [0.3, 0.4, 0.3, 0.3]
        ok, pin, pout = mod._never_worsen_guard(p_in, p_out, [0, 1], 0.02)
        assert ok
        assert abs(pin - 0.85) < 1e-9
        assert abs(pout - 0.35) < 1e-9


class TestVerdrahtung:
    @pytest.mark.parametrize("mod", _MODULE, ids=_IDS)
    def test_aufrufstellen_vorhanden(self, mod):
        """Die Produktionsfunktion nutzt beide Fixes (Guard gegen Revert der Aufrufstelle)."""
        src = inspect.getsource(mod)
        assert "_maske_auslauf_fade(maske, _FADE)" in src
        assert "_never_worsen_guard(p_werte, _p_out_werte, _trigger_indizes, _NW_MARGIN)" in src
