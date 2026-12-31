"""Blade sections against the published tables. Everything is measured from the generated points."""
import numpy as np
import pytest
from scipy.interpolate import PchipInterpolator

import bseries_geometry as g
from reference import V, geom_for, measure, published_v

D = 0.25


RADII = np.arange(15, 100) / 100  # includes every radius printed in the tables


def blade(Z=4, P_D=1.0, Ae_Ao=0.70, rake=0.0, n=401):
    secs = g.blade_sections(D, Z, P_D, Ae_Ao, rake, 0.2, n, None, r_R=RADII)
    return {round(2 * q["r"] / D, 4): q for q in map(measure, secs)}


@pytest.mark.parametrize("P_D", [0.5, 1.013, 1.4])
def test_pitch_of_every_section_equals_the_request(P_D):
    for q in blade(P_D=P_D).values():
        assert q["pitch"] / D == pytest.approx(P_D, rel=2e-3)


def test_every_section_lies_on_a_cylinder():
    assert max(q["r_spread"] for q in blade().values()) < 1e-12


@pytest.mark.parametrize("Z", [3, 4, 5, 6, 7])
def test_chord_and_thickness_match_table_1(Z):
    b, ae = blade(Z=Z), 0.70
    for r, c, _, _, Ar, Br in geom_for(Z)[:-1]:
        assert b[round(r, 4)]["chord"] / D == pytest.approx(c * ae / Z, rel=1e-4), f"chord at {r}"
        assert b[round(r, 4)]["t_max"] / D == pytest.approx(Ar - Br * Z, rel=1e-3), f"thickness at {r}"


@pytest.mark.parametrize("Z", [3, 4])
def test_leading_edge_and_maximum_thickness_positions_match_table_1(Z):
    b = blade(Z=Z)
    for r, _, a, bc, _, _ in geom_for(Z)[:-1]:
        q = b[round(r, 4)]
        assert q["le_to_generator"] / q["chord"] == pytest.approx(a, abs=2e-3), f"a/c at {r}"
        assert q["le_to_max_t"] / q["chord"] == pytest.approx(bc, abs=2e-3), f"b/c at {r}"


@pytest.mark.parametrize("r_R", [0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9])
def test_section_ordinates_match_tables_2_and_3(r_R):
    q = blade()[r_R]
    x_mt = q["le_to_generator"] - q["le_to_max_t"]
    x = q["xf"] - x_mt
    P = np.where(x > 0, x / x.max(), -x / x.min())
    face, back = q["yf"] / q["t_max"], q["yb"] / q["t_max"]
    for p, v1 in published_v("V1", r_R).T:
        i = int(np.argmin(abs(P - p)))
        assert P[i] == pytest.approx(p, abs=1e-3)
        assert face[i] == pytest.approx(v1, abs=2e-3), f"V1 at P={p}"
    for p, v2 in published_v("V2", r_R).T:
        i = int(np.argmin(abs(P - p)))
        assert back[i] - face[i] == pytest.approx(v2, abs=2e-3), f"V2 at P={p}"


def test_all_table_entries_were_loaded():
    assert (len(V["V1"]), len(V["V2"])) == (180, 240)


@pytest.mark.parametrize("rake", [-10.0, 0.0, 15.0])
def test_rake_angle_is_recovered_and_positive_means_aft(rake):
    # The back (suction side) faces the direction of travel, +Z here. Carlton eq. 3.9: positive rake is astern.
    b = blade(rake=rake)
    lo, hi = b[0.2], b[0.9]
    assert hi["yb"].max() > abs(hi["yf"]).max()
    slope = (hi["z_generator"] - lo["z_generator"]) / (hi["r"] - lo["r"])
    assert np.degrees(np.arctan(-slope)) == pytest.approx(rake, abs=0.05)


def expanded_area_ratio(Z, Ae_Ao, hub=0.167):
    secs = [measure(s) for s in g.blade_sections(D, Z, 1.0, Ae_Ao, 0.0, hub, 41, 200)]
    r = np.array([q["r"] for q in secs] + [D / 2])
    c = np.array([q["chord"] for q in secs] + [0.0])
    fine = np.linspace(hub * D / 2, D / 2, 4001)
    return Z * np.trapezoid(PchipInterpolator(r, c)(fine), fine) / (np.pi * D ** 2 / 4)


@pytest.mark.parametrize("Z,Ae_Ao", [(3, 0.50), (4, 0.695), (5, 0.75), (7, 0.85)])
def test_expanded_area_is_within_half_a_percent_of_the_request(Z, Ae_Ao):
    # Ae/Ao only scales the chords. That their area then adds up to it is a check on the whole outline.
    assert expanded_area_ratio(Z, Ae_Ao) / Ae_Ao == pytest.approx(1.0, abs=0.005)


def test_geometry_scales_with_diameter():
    a = g.blade_sections(0.1, 4, 1.0, 0.7, 15.0, 0.2, 21, 10)
    b = g.blade_sections(3.0, 4, 1.0, 0.7, 15.0, 0.2, 21, 10)
    np.testing.assert_allclose(b, 30 * a, rtol=1e-10, atol=1e-14)


@pytest.mark.parametrize("Z", [3, 4])
def test_leading_edge_outline_has_no_hook_at_the_tip(Z):
    # The outline drawn in the published plan of the series is convex: its slope never turns back outwards.
    secs = [measure(s) for s in g.blade_sections(D, Z, 1.0, 0.7, 0.0, 0.2, 41, None, r_R=np.linspace(0.8, 0.998, 60))]
    slope = np.diff([q["le_to_generator"] for q in secs]) / np.diff([q["r"] for q in secs])
    assert np.diff(slope).max() < 0
