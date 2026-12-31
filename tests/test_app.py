"""The real Tk window, driven through its own buttons and fields. Only the file and message dialogs are replaced."""
import os
import sys
import tkinter as tk

import numpy as np
import pytest
import trimesh

import BSeries_Generator as app_module


@pytest.fixture(scope="module")
def root():
    try:
        r = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f"no display: {e}")
    yield r
    r.destroy()


@pytest.fixture
def app(root, monkeypatch):
    for w in root.winfo_children():
        w.destroy()
    a = app_module.BSeriesGeneratorApp(root)
    a.messages = []
    for kind in ("showinfo", "showerror"):
        monkeypatch.setattr(app_module.messagebox, kind, lambda t, m, kind=kind: a.messages.append((kind, m)))
    return a


def save_to(monkeypatch, path):
    monkeypatch.setattr(app_module.filedialog, "asksaveasfilename", lambda **k: str(path))


def fill(app, **values):
    for start, value in values.items():
        name = next(n for n in app.params if n.startswith(start))
        app.params[name].set(value)


def click(app, text):
    def walk(w):
        yield w
        for c in w.winfo_children():
            yield from walk(c)
    next(w for w in walk(app.root) if w.winfo_class() == "TButton" and text in w.cget("text")).invoke()
    app.root.update()


def test_xyz_button_writes_plain_columns(app, tmp_path, monkeypatch):
    save_to(monkeypatch, tmp_path / "p.txt")
    fill(app, Chord="20", Radial="12")
    click(app, "XYZ")
    pts = np.loadtxt(tmp_path / "p.txt")  # fails if there is a heading
    assert pts.shape == (12 * 2 * 20, 3)
    r = np.hypot(pts[:, 0], pts[:, 1])
    assert r.min() == pytest.approx(0.9 * 0.2 * 0.11925 / 2, abs=2e-6)
    assert r.max() == pytest.approx(0.998 * 0.11925 / 2, abs=2e-6)
    assert app.messages[0][0] == "showinfo"


@pytest.mark.parametrize("ext", ["stl", "obj"])
def test_export_button_writes_the_requested_propeller(app, tmp_path, monkeypatch, ext):
    save_to(monkeypatch, tmp_path / f"p.{ext}")
    fill(app, Diameter="0.25", Number="5", Expanded="0.75", Chord="30", Radial="15")
    click(app, "Export 3D CAD")
    m = trimesh.load(tmp_path / f"p.{ext}")
    assert m.is_watertight and m.volume > 0
    assert 2 * np.hypot(m.vertices[:, 0], m.vertices[:, 1]).max() == pytest.approx(0.25, rel=1e-5)
    assert app.messages == [("showinfo", "Full 5-blade 3D Mesh saved successfully!")]


def test_step_without_cadquery_says_what_to_install(app, tmp_path, monkeypatch):
    save_to(monkeypatch, tmp_path / "p.step")
    monkeypatch.setitem(sys.modules, "cadquery", None)
    click(app, "Export 3D CAD")
    assert app.messages[0][0] == "showerror" and "pip install cadquery" in app.messages[0][1]


def test_cancelled_save_writes_nothing(app, tmp_path, monkeypatch):
    save_to(monkeypatch, "")
    click(app, "Export 3D CAD")
    assert app.status_label.cget("text") == "Save cancelled." and app.messages == []


def test_view_button_opens_the_plot(app, monkeypatch):
    monkeypatch.setattr(app_module.plt, "show", lambda: None)
    click(app, "View 3D")
    axes = app_module.plt.gcf().axes[0]
    assert len(axes.collections[0].get_facecolor()) > 1000
    app_module.plt.close("all")


@pytest.mark.parametrize("field,value,words", [
    ("Diameter", "abc", "must be a number"), ("Diameter", "-1", "between"), ("Diameter", "nan", "between"),
    ("Number", "0", "between 2 and 7"), ("Number", "8", "between 2 and 7"), ("Number", "4.5", "whole number"),
    ("Pitch", "0", "between"), ("Expanded", "", "must be a number"), ("Expanded", "-0.5", "between"),
    ("Hub", "0", "between"), ("Hub", "0.99", "between"), ("Rake", "90", "between"),
    ("Chord", "1", "between"), ("Radial", "1", "between"),
])
def test_bad_input_names_the_field_and_writes_nothing(app, tmp_path, monkeypatch, field, value, words):
    save_to(monkeypatch, tmp_path / "p.stl")
    fill(app, **{field: value})
    click(app, "Export 3D CAD")
    (kind, message), = app.messages
    assert kind == "showerror" and message.startswith(field) and words in message
    assert not os.path.exists(tmp_path / "p.stl")


@pytest.mark.parametrize("values", [
    dict(Number="2", Pitch="0.3", Expanded="1.2"), dict(Number="7", Pitch="3", Expanded="1.2"),
    dict(Number="7", Pitch="0.5", Expanded="0.2", Hub="0.15"), dict(Number="3", Hub="0.5", Rake="-20"),
])
def test_extreme_but_legal_inputs_still_give_one_closed_solid(app, tmp_path, monkeypatch, values):
    save_to(monkeypatch, tmp_path / "p.stl")
    fill(app, Chord="40", Radial="20", **values)
    click(app, "Export 3D CAD")
    m = trimesh.load(tmp_path / "p.stl")
    assert m.is_watertight and m.volume > 0 and len(m.split(only_watertight=False)) == 1
    if "Pitch" in values:
        assert "Note:" in app.messages[0][1]
