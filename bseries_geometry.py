"""Geometry and file export for Wageningen B-series propellers. No GUI code here."""
import os

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator


# Tables 1, 2 and 3 of Oosterveld and van Oossanen, "Further computer-analyzed data of the
# Wageningen B-screw series", International Shipbuilding Progress, vol. 22, no. 251, July 1975.
R_TABLE = np.array([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])

# Four to seven blades: chord c*Z/(D*Ae/Ao), leading edge to generator line a/c, leading edge to
# maximum thickness b/c. The paper prints b/c = 0 at the tip because the chord is zero there. The
# value at 0.9 is kept instead, so that the ratio does not collapse just before the tip.
C_TABLE = np.array([1.662, 1.882, 2.050, 2.152, 2.187, 2.144, 1.970, 1.582, 0.0])
A_TABLE = np.array([0.617, 0.613, 0.601, 0.586, 0.561, 0.524, 0.463, 0.351, 0.0])
B_TABLE = np.array([0.350, 0.350, 0.351, 0.355, 0.389, 0.443, 0.479, 0.500, 0.500])

# Three blades
C_TABLE_3 = np.array([1.633, 1.832, 2.000, 2.120, 2.186, 2.168, 2.127, 1.657, 0.0])
A_TABLE_3 = np.array([0.616, 0.611, 0.599, 0.583, 0.558, 0.526, 0.481, 0.400, 0.0])
B_TABLE_3 = np.array([0.350, 0.350, 0.350, 0.355, 0.389, 0.442, 0.478, 0.500, 0.500])

# Maximum thickness t/D = Ar - Br * Z, for every blade number
AR_TABLE = np.array([0.0526, 0.0464, 0.0402, 0.0340, 0.0278, 0.0216, 0.0154, 0.0092, 0.0030])
BR_TABLE = np.array([0.0040, 0.0035, 0.0030, 0.0025, 0.0020, 0.0015, 0.0010, 0.0005, 0.0000])

# Section shape. P is -1 at the trailing edge, 0 at maximum thickness and +1 at the leading edge.
P_TABLE = np.array([-1.0, -0.95, -0.9, -0.8, -0.7, -0.6, -0.5, -0.4, -0.2, 0.0,
                    0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0])

R_V1 = np.array([0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 1.0])
V1_TABLE = np.array([
    [.3000, .2824, .2650, .2300, .1950, .1610, .1280, .0955, .0365, 0,
     .0096, .0384, .0615, .0920, .1320, .1870, .2230, .2642, .3150, .3860],
    [.2826, .2630, .2400, .1967, .1570, .1207, .0880, .0592, .0172, 0,
     .0049, .0304, .0520, .0804, .1180, .1685, .2000, .2353, .2821, .3560],
    [.2598, .2372, .2115, .1651, .1246, .0899, .0579, .0350, .0084, 0,
     .0031, .0224, .0417, .0669, .1008, .1465, .1747, .2068, .2513, .3256],
    [.2306, .2040, .1790, .1333, .0943, .0623, .0376, .0202, .0033, 0,
     .0027, .0148, .0300, .0503, .0790, .1191, .1445, .1760, .2186, .2923],
    [.1467, .1200, .0972, .0630, .0395, .0214, .0116, .0044, 0, 0,
     0, .0033, .0090, .0189, .0357, .0637, .0833, .1088, .1467, .2181],
    [.0522, .0420, .0330, .0190, .0100, .0040, .0012, 0, 0, 0,
     0, 0, .0008, .0034, .0085, .0211, .0328, .0500, .0778, .1278],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
     0, 0, 0, 0, 0, .0006, .0022, .0067, .0169, .0382],
    [0] * 20,
    [0] * 20,
])

R_V2 = np.array([0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 1.0])
V2_TABLE = np.array([
    [0, .0540, .1325, .2870, .4280, .5585, .6770, .7805, .9360, 1,
     .9760, .8825, .8055, .7105, .5995, .4520, .3665, .2600, .1300, 0],
    [0, .0640, .1455, .3060, .4535, .5842, .6995, .7984, .9446, 1,
     .9750, .8875, .8170, .7277, .6190, .4777, .3905, .2840, .1560, 0],
    [0, .0725, .1567, .3228, .4740, .6050, .7184, .8139, .9519, 1,
     .9751, .8899, .8259, .7415, .6359, .4982, .4108, .3042, .1758, 0],
    [0, .0800, .1670, .3360, .4885, .6195, .7335, .8265, .9583, 1,
     .9750, .8920, .8315, .7520, .6505, .5130, .4265, .3197, .1890, 0],
    [0, .0905, .1810, .3500, .5040, .6353, .7525, .8415, .9645, 1,
     .9725, .8933, .8345, .7593, .6590, .5220, .4335, .3235, .1935, 0],
    [0, .0950, .1865, .3569, .5140, .6439, .7580, .8456, .9639, 1,
     .9710, .8880, .8275, .7478, .6430, .5039, .4135, .3056, .1750, 0],
    [0, .0965, .1885, .3585, .5110, .6415, .7530, .8426, .9613, 1,
     .9690, .8790, .8090, .7200, .6060, .4620, .3775, .2720, .1485, 0],
    [0, .0975, .1900, .3600, .5100, .6400, .7500, .8400, .9600, 1,
     .9675, .8660, .7850, .6840, .5615, .4140, .3300, .2337, .1240, 0],
    [0, .0975, .1900, .3600, .5100, .6400, .7500, .8400, .9600, 1,
     .9635, .8520, .7635, .6545, .5265, .3765, .2925, .2028, .1050, 0],
    [0, .0975, .1900, .3600, .5100, .6400, .7500, .8400, .9600, 1,
     .9615, .8450, .7550, .6455, .5160, .3660, .2830, .1950, .1000, 0],
    [0, .0975, .1900, .3600, .5100, .6400, .7500, .8400, .9600, 1,
     .9600, .8400, .7500, .6400, .5100, .3600, .2775, .1900, .0975, 0],
    [0, .0975, .1900, .3600, .5100, .6400, .7500, .8400, .9600, 1,
     .9600, .8400, .7500, .6400, .5100, .3600, .2775, .1900, .0975, 0],
])


def check_inputs(D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial):
    """Raise ValueError for values that cannot give a propeller. Return notes for values outside the series."""
    limits = [
        ("Diameter (m)", D, 1e-3, 100), ("Number of Blades (Z)", Z, 2, 7),
        ("Pitch/Diameter (P/D)", P_D, 0.1, 5), ("Expanded Area Ratio (Ae/Ao)", Ae_Ao, 0.05, 1.5),
        ("Rake Angle (deg)", rake_deg, -45, 45), ("Hub/Diameter Ratio (d/D)", d_D, 0.15, 0.5),
        ("Chord Points (per slice)", num_points, 10, 1000), ("Radial Slices (smoothness)", num_radial, 5, 500),
    ]
    for name, value, low, high in limits:
        if not low <= value <= high:  # also catches nan
            raise ValueError(f"{name} must be between {low:g} and {high:g}. You entered {value:g}.")
    notes = []
    if Z == 2:
        notes.append("The 1975 paper has no two-blade table, so the three-blade outline is used.")
    if not 0.5 <= P_D <= 1.4:
        notes.append("P/D is outside the series range of 0.5 to 1.4.")
    if not 0.30 <= Ae_Ao <= 1.05:
        notes.append("Ae/Ao is outside the series range of 0.30 to 1.05.")
    return notes


def section_shape(r_R, P):
    """V1 and V2 at one radius. PCHIP goes through every table value and does not overshoot."""
    shapes = []
    for radii, table in ((R_V1, V1_TABLE), (R_V2, V2_TABLE)):
        row = PchipInterpolator(radii, table)(np.clip(r_R, radii[0], radii[-1]))
        shapes.append(PchipInterpolator(P_TABLE, row)(P))
    return shapes


def outline(Z, r_R):
    """Leading edge a and trailing edge c - a, measured from the generator line, times Z/(D*Ae/Ao).

    Both follow sqrt(1 - r/R) times a smooth curve through the table. The square root is the usual
    form for a blade outline (Carlton, Marine Propellers and Propulsion, section 3.5). It rounds the
    tip between 0.9 and 1.0, where the table has no values.
    """
    # the paper has no table for two blades, so those use the three-blade one
    c, a = (C_TABLE_3, A_TABLE_3) if Z <= 3 else (C_TABLE, A_TABLE)
    root = np.sqrt(1 - R_TABLE[:-1])
    return [np.sqrt(1 - r_R) * CubicSpline(R_TABLE[:-1], (part * c)[:-1] / root)(r_R) for part in (a, 1 - a)]


def slice_radii(d_D, num_radial):
    """r/R of each slice, closer together towards the tip where the outline turns quickly."""
    # Stop at 0.998, because the chord is zero at 1.0. tip_point() closes the blade from there.
    # Start at d_D * 0.90 so the blade penetrates the custom hub for a perfect solid union
    return d_D * 0.90 + (0.998 - d_D * 0.90) * np.sin(np.linspace(0, np.pi / 2, num_radial))


def blade_sections(D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial, r_R=None):
    """Points of one blade, shape (number of slices, 2 * num_points, 3), in metres.

    Each section runs along the face and then back along the back of the blade.
    Pass r_R to choose the slices yourself instead of using slice_radii().
    """
    # Smooth interpolation of the radial parameters to create many slices
    r_R = slice_radii(d_D, num_radial) if r_R is None else np.asarray(r_R, dtype=float)
    lead, trail = outline(Z, r_R)
    c_r_const = lead + trail
    a_r_c_r = lead / c_r_const
    b_r_c_r = PchipInterpolator(R_TABLE, B_TABLE_3 if Z <= 3 else B_TABLE)(np.maximum(r_R, R_TABLE[0]))
    t_r_D = CubicSpline(R_TABLE, AR_TABLE - BR_TABLE * Z)(r_R)

    P_smooth = np.linspace(1.0, -1.0, num_points)
    rake_rad = np.radians(rake_deg)

    sections_points = []

    # Process each radial section
    for i in range(len(r_R)):
        r = r_R[i] * (D / 2.0)
        chord = c_r_const[i] * D * (Ae_Ao / Z)
        t_max = t_r_D[i] * D
        pitch = P_D * D
        pitch_angle = np.arctan(pitch / (2 * np.pi * r))
        # +Z is the direction of travel (the back of the blade faces it), so aft rake goes to -Z
        rake_offset = -(r - (0.2 * D / 2.0)) * np.tan(rake_rad)

        V1_smooth, V2_smooth = section_shape(r_R[i], P_smooth)
        y_face = V1_smooth * t_max
        y_back = (V1_smooth + V2_smooth) * t_max

        # Distance along the pitch line from the generator line. The leading edge is a ahead of that
        # line and maximum thickness (P = 0) sits b behind the leading edge, so P > 0 covers a
        # length b and P < 0 a length c - b.
        from_max_t = np.where(P_smooth > 0, P_smooth * b_r_c_r[i], P_smooth * (1 - b_r_c_r[i])) * chord
        s_dist = from_max_t + (a_r_c_r[i] - b_r_c_r[i]) * chord

        current_section = []
        # Face
        for j in range(num_points):
            axial_f = s_dist[j] * np.sin(pitch_angle) + y_face[j] * np.cos(pitch_angle) + rake_offset
            tangential_f = s_dist[j] * np.cos(pitch_angle) - y_face[j] * np.sin(pitch_angle)
            theta_f = tangential_f / r
            x, y, z = r * np.cos(theta_f), r * np.sin(theta_f), axial_f
            current_section.append([x, y, z])
        # Back
        for j in range(num_points - 1, -1, -1):
            axial_b = s_dist[j] * np.sin(pitch_angle) + y_back[j] * np.cos(pitch_angle) + rake_offset
            tangential_b = s_dist[j] * np.cos(pitch_angle) - y_back[j] * np.sin(pitch_angle)
            theta_b = tangential_b / r
            x, y, z = r * np.cos(theta_b), r * np.sin(theta_b), axial_b
            current_section.append([x, y, z])

        sections_points.append(current_section)

    sections_points = np.array(sections_points)
    return sections_points


def xyz_lines(sections_points):
    """X, Y, Z columns without a heading, because SolidWorks does not accept one."""
    lines = []
    for sec in sections_points:
        for x, y, z in sec:
            lines.append(f"{x:.6f}\t{y:.6f}\t{z:.6f}")
    return lines


def tip_point(D, Z, P_D, rake_deg):
    """The blade tip at r = D/2, where the chord is zero, at half the tip thickness."""
    R = D / 2.0
    pitch_angle = np.arctan(P_D / np.pi)
    y = 0.5 * (AR_TABLE[-1] - BR_TABLE[-1] * Z) * D
    theta = -y * np.sin(pitch_angle) / R
    axial = y * np.cos(pitch_angle) - 0.8 * R * np.tan(np.radians(rake_deg))
    return np.array([R * np.cos(theta), R * np.sin(theta), axial])


def blade_mesh(sections_points, tip):
    """One closed blade: side strips, a cap over the root section and a fan to the tip point."""
    num_sec, n = len(sections_points), len(sections_points[0]) // 2
    # The back repeats the two edge points of the face, so leave those out
    loop = np.r_[0:n, n + 1:2 * n - 1]
    m = len(loop)
    vertices = np.vstack([sections_points[:, loop].reshape(-1, 3), tip])

    i, j = np.meshgrid(np.arange(num_sec - 1) * m, np.arange(m), indexing='ij')
    j_next = (j + 1) % m
    p1, p2, p3, p4 = (q.ravel() for q in (i + j, i + j_next, i + m + j, i + m + j_next))
    faces = [np.c_[p1, p3, p2], np.c_[p2, p3, p4]]

    # Root cap: strips between the face and the back
    f = np.arange(n)
    bk = np.r_[0, np.arange(m - 1, n - 1, -1), n - 1]
    faces += [np.c_[f[:-1], f[1:], bk[1:]][:-1], np.c_[f[:-1], bk[1:], bk[:-1]][1:]]

    # Tip fan
    last, k = (num_sec - 1) * m, np.arange(m)
    faces.append(np.c_[last + k, np.full(m, len(vertices) - 1), last + (k + 1) % m])
    return vertices, np.vstack(faces)


def hub_size(sections_points, D, d_D):
    """Hub radius and axial limits. The hub covers the blade root with a margin of 0.05 D each side."""
    root_z = sections_points[0][:, 2]
    return d_D * D / 2.0, root_z.min() - 0.05 * D, root_z.max() + 0.05 * D


def hub_mesh(R_hub, z_min, z_max, num_theta=120):
    """A closed cylinder."""
    th = np.arange(num_theta) * 2 * np.pi / num_theta
    ring = np.c_[R_hub * np.cos(th), R_hub * np.sin(th)]
    vertices = np.vstack([np.c_[ring, np.full(num_theta, z_min)], np.c_[ring, np.full(num_theta, z_max)],
                          [[0, 0, z_min], [0, 0, z_max]]])
    j = np.arange(num_theta)
    k = (j + 1) % num_theta
    n = num_theta
    faces = np.vstack([np.c_[j, k, n + j], np.c_[k, n + k, n + j],
                       np.c_[np.full(n, 2 * n), k, j], np.c_[np.full(n, 2 * n + 1), n + j, n + k]])
    return vertices, faces


def build_parts(sections_points, tip, D, Z, d_D):
    """Every blade and the hub as separate closed bodies: a list of (vertices, faces)."""
    vertices, faces = blade_mesh(sections_points, tip)
    parts = []
    for blade in range(Z):
        c_a, s_a = np.cos(blade * 2 * np.pi / Z), np.sin(blade * 2 * np.pi / Z)
        parts.append((vertices @ np.array([[c_a, s_a, 0], [-s_a, c_a, 0], [0, 0, 1]]), faces))
    parts.append(hub_mesh(*hub_size(sections_points, D, d_D)))
    return parts


def build_mesh(sections_points, tip, D, Z, d_D):
    """All bodies in one list of triangles. They overlap at the roots, which is fine for a preview."""
    parts = build_parts(sections_points, tip, D, Z, d_D)
    offsets = np.cumsum([0] + [len(v) for v, _ in parts[:-1]])
    return np.vstack([v for v, _ in parts]), np.vstack([f + o for (_, f), o in zip(parts, offsets)])


def build_solid(sections_points, tip, D, Z, d_D):
    """Union of the blades and the hub: one closed surface with nothing left inside it."""
    from manifold3d import Error, Manifold, Mesh64, OpType
    bodies = [Manifold(Mesh64(np.ascontiguousarray(v / D), np.ascontiguousarray(f, dtype=np.uint64)))
              for v, f in build_parts(sections_points, tip, D, Z, d_D)]
    solid = Manifold.batch_boolean(bodies, OpType.Add)
    if solid.status() != Error.NoError or solid.is_empty():
        raise ValueError(f"The blades and the hub could not be joined ({solid.status()}).")
    out = solid.to_mesh64()
    return np.asarray(out.vert_properties)[:, :3] * D, np.asarray(out.tri_verts).astype(np.int64)


def write_step(sections_points, tip, D, Z, d_D, save_path):
    """One NURBS solid in millimetres, which is the unit CadQuery writes in the STEP header."""
    try:
        import cadquery as cq
        from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    except ImportError:
        raise ImportError("STEP export needs CadQuery. Install it with: pip install cadquery") from None

    # One spline for the face and one for the back, so the sharp edges stay sharp
    loft = BRepOffsetAPI_ThruSections(False, False)
    loft.CheckCompatibility(False)
    root_edges = None
    for sec in sections_points * 1000:
        n = len(sec) // 2
        face, back = sec[:n], np.vstack([sec[n - 1], sec[n + 1:-1], sec[0]])
        edges = [cq.Edge.makeSpline([cq.Vector(*p) for p in side]) for side in (face, back)]
        root_edges = root_edges or edges
        loft.AddWire(cq.Wire.assembleEdges(edges).wrapped)
    loft.AddVertex(cq.Vertex.makeVertex(*(tip * 1000)).wrapped)
    loft.Build()

    # The root section is curved, so the loft leaves it open. Close it before the union.
    sides = cq.Shape.cast(loft.Shape()).Faces()
    blade = cq.Solid.makeSolid(cq.Shell.makeShell(sides + [cq.Face.makeNSidedSurface(root_edges, [])]))

    R_hub, z_min, z_max = (1000 * q for q in hub_size(sections_points, D, d_D))
    hub = cq.Solid.makeCylinder(R_hub, z_max - z_min, cq.Vector(0, 0, z_min))
    axis = cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)
    propeller = hub.fuse(*[blade.rotate(*axis, k * 360.0 / Z) for k in range(Z)])
    solids = propeller.Solids()
    if len(solids) != 1 or not solids[0].isValid():
        raise ValueError("The STEP solid could not be built for these parameters. Export STL or OBJ instead.")
    cq.exporters.export(cq.Workplane(obj=solids[0]), save_path, exportType="STEP")


def write_obj(vertices, faces, save_path):
    with open(save_path, 'w') as f:
        f.write("# Wageningen B-Series Propeller Generator\n")
        for v in vertices:
            f.write(f"v {v[0]:.9f} {v[1]:.9f} {v[2]:.9f}\n")
        for face in faces:
            # OBJ uses 1-based indexing
            f.write(f"f {face[0]+1} {face[1]+1} {face[2]+1}\n")


def write_stl(vertices, faces, save_path):
    from stl import mesh
    prop_mesh = mesh.Mesh(np.zeros(faces.shape[0], dtype=mesh.Mesh.dtype))
    prop_mesh.vectors[:] = vertices[faces]
    prop_mesh.save(save_path)


def export_model(save_path, D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial):
    """Write the full propeller. The file extension picks the format: .step, .obj, otherwise STL."""
    ext = os.path.splitext(save_path)[1].lower()
    is_step = ext in ('.step', '.stp')
    if is_step:  # splines need fewer points, and every extra one slows the solid modeller down
        num_points, num_radial = min(num_points, 60), min(num_radial, 20)
    sections_points = blade_sections(D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial)
    tip = tip_point(D, Z, P_D, rake_deg)
    if is_step:
        write_step(sections_points, tip, D, Z, d_D, save_path)
    else:
        vertices, faces = build_solid(sections_points, tip, D, Z, d_D)
        (write_obj if ext == '.obj' else write_stl)(vertices, faces, save_path)
