"""Exported files, read back from disk. Volumes and shapes are checked against independent calculations."""
import numpy as np
import pytest
import trimesh

import bseries_geometry as g
from reference import measure

# name: (D, Z, P/D, Ae/Ao, rake, d/D, chord points, radial slices)
DESIGNS = {
    "default B4-70": (0.11925, 4, 1.013, 0.695, 15.0, 0.20, 100, 40),
    "B2-30": (0.25, 2, 1.0, 0.30, 5.0, 0.20, 40, 25),
    "B3-35 low pitch": (3.0, 3, 0.5, 0.35, 0.0, 0.20, 40, 25),
    "B5-105 wide blades": (0.25, 5, 0.5, 1.05, 15.0, 0.20, 40, 25),
    "B7-85 high pitch": (0.25, 7, 1.4, 0.85, 15.0, 0.18, 40, 25),
}


def load(path, D):
    m = trimesh.load(path, process=False)
    if m.is_empty:
        raise AssertionError("empty mesh")
    m.merge_vertices()
    return m


@pytest.fixture(scope="module", params=[(n, e) for n in DESIGNS for e in ("stl", "obj")],
                ids=lambda p: f"{p[0]} {p[1]}")
def exported(request, tmp_path_factory):
    name, ext = request.param
    path = str(tmp_path_factory.mktemp("mesh") / f"p.{ext}")
    g.export_model(path, *DESIGNS[name])
    return DESIGNS[name], load(path, DESIGNS[name][0])


def test_file_is_one_closed_solid_with_outward_normals(exported):
    _, m = exported
    assert m.is_watertight and m.is_winding_consistent
    assert m.volume > 0
    assert len(m.split(only_watertight=False)) == 1
    assert m.euler_number == 2  # no holes or tunnels


def test_no_zero_area_triangles(exported):
    (D, *_), m = exported
    assert m.area_faces.min() > 1e-14 * D ** 2


def test_rays_never_enter_the_solid_twice(exported):
    # Overlapping bodies would give enter, enter, exit, exit. One clean surface alternates.
    (D, *_), m = exported
    rng = np.random.default_rng(1)
    r, t = 0.45 * D * np.sqrt(rng.random(600)), 2 * np.pi * rng.random(600)
    origins = np.c_[r * np.cos(t), r * np.sin(t), np.full(600, m.bounds[0, 2] - D)]
    big = trimesh.Trimesh(m.vertices / D, m.faces, process=False)
    hits, rays, tris = big.ray.intersects_location(origins / D, np.tile([0.0, 0.0, 1.0], (600, 1)))
    assert len(set(rays)) > 100
    for k in set(rays):
        sel = rays == k
        order = np.argsort(hits[sel][:, 2])
        depth = np.cumsum(-np.sign(big.face_normals[tris[sel]][order, 2]))
        assert depth.min() == 0 and depth.max() == 1 and depth[-1] == 0


def test_diameter_and_hub(exported):
    (D, Z, _, _, _, d_D, *_), m = exported
    r = np.hypot(m.vertices[:, 0], m.vertices[:, 1])
    assert 2 * r.max() == pytest.approx(D, rel=1e-6)
    # nothing is left inside the hub, so the smallest radius in the file is the hub surface
    assert 2 * r.min() == pytest.approx(d_D * D, rel=1e-3)


def test_blade_count_and_rotational_symmetry(exported):
    (D, Z, *_), m = exported
    tips = m.vertices[np.hypot(m.vertices[:, 0], m.vertices[:, 1]) > 0.49999 * D]
    angles = np.sort(np.degrees(np.arctan2(tips[:, 1], tips[:, 0])) % 360)
    assert len(angles) == Z
    np.testing.assert_allclose(np.diff(angles), 360 / Z, atol=1e-3)
    big = trimesh.Trimesh(m.vertices / D, m.faces, process=False)
    turned = big.copy()
    turned.apply_transform(trimesh.transformations.rotation_matrix(2 * np.pi / Z, [0, 0, 1]))
    pts = turned.sample(400, seed=1)
    assert trimesh.proximity.closest_point(big, pts)[1].max() < 1e-3


def blade_volume(design):
    """Volume of one blade outside the hub: area of each unrolled section integrated over the radius."""
    D, Z, P_D, Ae_Ao, rake, d_D, *_ = design
    secs = [measure(s) for s in g.blade_sections(D, Z, P_D, Ae_Ao, rake, d_D, 401, 400)]
    r = np.array([q["r"] for q in secs] + [D / 2])
    area = np.array([q["area"] for q in secs] + [0.0])
    fine = np.linspace(d_D * D / 2, D / 2, 5001)
    return np.trapezoid(np.interp(fine, r, area), fine)


def test_volume_matches_section_areas_plus_hub(tmp_path):
    design = DESIGNS["default B4-70"]
    D, Z, *_, d_D, _, _ = design
    g.export_model(str(tmp_path / "p.stl"), *design)
    m = load(tmp_path / "p.stl", D)
    on_hub = np.hypot(m.vertices[:, 0], m.vertices[:, 1]) < 1.0001 * d_D * D / 2
    hub = np.pi * (d_D * D / 2) ** 2 * np.ptp(m.vertices[on_hub][:, 2])
    assert m.volume == pytest.approx(hub + Z * blade_volume(design), rel=2e-3)


def test_blade_volume_converges_with_resolution():
    design = DESIGNS["default B4-70"]
    D, Z, P_D, Ae_Ao, rake, d_D, *_ = design
    tip = g.tip_point(D, Z, P_D, rake)
    vols = [trimesh.Trimesh(*g.blade_mesh(g.blade_sections(D, Z, P_D, Ae_Ao, rake, d_D, n, m), tip)).volume
            for n, m in [(13, 6), (25, 11), (49, 21), (97, 41), (385, 161)]]
    err = [abs(v / vols[-1] - 1) for v in vols[:-1]]
    assert all(b < a / 2 for a, b in zip(err, err[1:])), err
    assert err[-1] < 2e-3


cq = pytest.importorskip("cadquery", reason="STEP export needs CadQuery")


@pytest.mark.parametrize("name", ["default B4-70", "B7-85 high pitch"])
def test_step_is_one_valid_solid_and_agrees_with_the_stl(tmp_path, name):
    design = DESIGNS[name]
    D = design[0]
    g.export_model(str(tmp_path / "p.step"), *design)
    g.export_model(str(tmp_path / "p.stl"), *design)
    solids = cq.importers.importStep(str(tmp_path / "p.step")).solids().vals()
    assert len(solids) == 1 and solids[0].isValid()
    # STEP is in millimetres, STL in metres. The solid is meshed finely first, because CadQuery's own
    # Volume() is an estimate that was 1.4 percent off on these curved faces.
    v, t = solids[0].tessellate(D * 0.1, 0.05)
    step = trimesh.Trimesh(np.array([p.toTuple() for p in v]) / 1000, np.array(t))
    stl = load(tmp_path / "p.stl", D)
    assert step.volume == pytest.approx(stl.volume, rel=3e-3)
    np.testing.assert_allclose(step.extents, stl.extents, rtol=2e-3)
    for a, b in ((step, stl), (stl, step)):
        gap = trimesh.proximity.closest_point(b, a.sample(3000, seed=1))[1]
        assert gap.max() < 1e-3 * D


def test_stl_and_obj_agree(tmp_path):
    design = DESIGNS["default B4-70"]
    for e in ("stl", "obj"):
        g.export_model(str(tmp_path / f"p.{e}"), *design)
    a, b = (load(tmp_path / f"p.{e}", design[0]) for e in ("stl", "obj"))
    assert a.volume == pytest.approx(b.volume, rel=1e-6)
    np.testing.assert_allclose(a.bounds, b.bounds, atol=1e-7)
