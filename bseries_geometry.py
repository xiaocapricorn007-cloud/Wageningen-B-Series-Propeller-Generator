"""Geometry and file export for Wageningen B-series propellers. No GUI code here."""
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


def section_shape(r_R, P):
    """V1 and V2 at one radius. PCHIP goes through every table value and does not overshoot."""
    shapes = []
    for radii, table in ((R_V1, V1_TABLE), (R_V2, V2_TABLE)):
        row = PchipInterpolator(radii, table)(np.clip(r_R, radii[0], radii[-1]))
        shapes.append(PchipInterpolator(P_TABLE, row)(P))
    return shapes


def blade_sections(D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial):
    """Points of one blade, shape (num_radial, 2 * num_points, 3), in metres.

    Each section runs along the face and then back along the back of the blade.
    """
    # Smooth interpolation of the radial parameters to create many slices
    three = Z <= 3  # the paper has no table for two blades, so those use the three-blade one
    cs_c = CubicSpline(R_TABLE, C_TABLE_3 if three else C_TABLE)
    cs_a = CubicSpline(R_TABLE, A_TABLE_3 if three else A_TABLE)
    cs_b = PchipInterpolator(R_TABLE, B_TABLE_3 if three else B_TABLE)
    cs_t = CubicSpline(R_TABLE, AR_TABLE - BR_TABLE * Z)

    # Stop at 0.99 to prevent zero-chord tip issues during 3D modeling
    # Start at d_D * 0.90 so the blade penetrates the custom hub for a perfect solid union
    r_R = np.linspace(d_D * 0.90, 0.99, num_radial)
    c_r_const = cs_c(r_R)
    a_r_c_r = cs_a(r_R)
    b_r_c_r = cs_b(np.maximum(r_R, R_TABLE[0]))
    t_r_D = cs_t(r_R)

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
    lines = ["X\tY\tZ"]
    for sec in sections_points:
        for x, y, z in sec:
            lines.append(f"{x:.6f}\t{y:.6f}\t{z:.6f}")
    return lines


def build_mesh(sections_points, D, Z, d_D):
    """Triangles for all the blades and the hub: (vertices, faces)."""
    # Triangulate
    vertices = []
    faces = []
    v_idx = 0

    # We always render all blades now
    Z_rot = Z

    # Build blades
    for blade in range(Z_rot):
        angle = blade * (2 * np.pi / Z)
        c_a, s_a = np.cos(angle), np.sin(angle)

        blade_start_idx = v_idx

        for sec in sections_points:
            for pt in sec:
                x_rot = pt[0] * c_a - pt[1] * s_a
                y_rot = pt[0] * s_a + pt[1] * c_a
                vertices.append([x_rot, y_rot, pt[2]])
                v_idx += 1

        num_sec = len(sections_points)
        pts_per_sec = len(sections_points[0])

        # Faces between sections
        for i in range(num_sec - 1):
            for j in range(pts_per_sec):
                j_next = (j + 1) % pts_per_sec

                p1 = blade_start_idx + i * pts_per_sec + j
                p2 = blade_start_idx + i * pts_per_sec + j_next
                p3 = blade_start_idx + (i + 1) * pts_per_sec + j
                p4 = blade_start_idx + (i + 1) * pts_per_sec + j_next

                faces.append([p1, p2, p3])
                faces.append([p2, p4, p3])

        # Cap tip by connecting to centroid
        tip_start = blade_start_idx + (num_sec - 1) * pts_per_sec
        tip_centroid_idx = v_idx
        t_cent = np.mean([vertices[tip_start + j] for j in range(pts_per_sec)], axis=0)
        vertices.append(t_cent)
        v_idx += 1
        for j in range(pts_per_sec):
            faces.append([tip_centroid_idx, tip_start + j, tip_start + (j+1)%pts_per_sec])

        # We will intentionally leave the root open so it seamlessly intersects with the hub body

    # Build Hub
    R_hub = (d_D * D) / 2.0 # Custom hub radius
    # Get z-limits from the blade roots to cover the entire attachment area
    all_z = [pt[2] for sec in sections_points for pt in sec]
    root_z = [pt[2] for pt in sections_points[0]]
    z_min = min(root_z) - 0.05 * D # extend front
    z_max = max(root_z) + 0.05 * D # extend back

    num_hub_theta = 120
    num_hub_z = 2
    hub_thetas = np.linspace(0, 2*np.pi, num_hub_theta)
    hub_zs = np.linspace(z_min, z_max, num_hub_z)

    hub_start_idx = v_idx
    for hz in hub_zs:
        for hth in hub_thetas:
            vertices.append([R_hub * np.cos(hth), R_hub * np.sin(hth), hz])
            v_idx += 1

    # Hub cylinder faces
    for i in range(num_hub_z - 1):
        for j in range(num_hub_theta):
            j_next = (j + 1) % num_hub_theta
            p1 = hub_start_idx + i * num_hub_theta + j
            p2 = hub_start_idx + i * num_hub_theta + j_next
            p3 = hub_start_idx + (i + 1) * num_hub_theta + j
            p4 = hub_start_idx + (i + 1) * num_hub_theta + j_next

            faces.append([p1, p2, p3])
            faces.append([p2, p4, p3])

    # Top Cap (z_max)
    top_center_idx = v_idx
    vertices.append([0, 0, z_max])
    v_idx += 1
    for j in range(num_hub_theta):
        faces.append([top_center_idx,
                      hub_start_idx + (num_hub_z - 1) * num_hub_theta + j,
                      hub_start_idx + (num_hub_z - 1) * num_hub_theta + (j+1)%num_hub_theta])

    # Bottom Cap (z_min)
    bottom_center_idx = v_idx
    vertices.append([0, 0, z_min])
    v_idx += 1
    for j in range(num_hub_theta):
        faces.append([bottom_center_idx,
                      hub_start_idx + (j+1)%num_hub_theta,
                      hub_start_idx + j])

    vertices = np.array(vertices)
    faces = np.array(faces)
    return vertices, faces


def write_step(sections_points, D, Z, d_D, save_path):
    import cadquery as cq

    # Rebuild as NURBS surfaces using CadQuery
    wires = []
    for sec in sections_points:
        pts = [cq.Vector(p[0], p[1], p[2]) for p in sec]

        # Filter out perfectly duplicate adjacent points which crash OpenCASCADE
        filtered_pts = [pts[0]]
        for p in pts[1:]:
            if (p - filtered_pts[-1]).Length > 1e-6:
                filtered_pts.append(p)

        # Close the loop
        if (filtered_pts[0] - filtered_pts[-1]).Length > 1e-6:
            filtered_pts.append(filtered_pts[0])

        edge = cq.Edge.makeSpline(filtered_pts)
        wire = cq.Wire.assembleEdges([edge])
        wires.append(wire)

    # Loft the wires for one blade
    solid = cq.Solid.makeLoft(wires)
    blade = cq.Workplane("XY").add(solid)

    # Rotate and union all blades
    propeller = None
    for b in range(Z):
        angle = b * (360.0 / Z)
        rotated_blade = blade.rotate((0,0,0), (0,0,1), angle)
        if propeller is None:
            propeller = rotated_blade
        else:
            propeller = propeller.union(rotated_blade)

    # Calculate Hub dimensions and union
    R_hub_cq = (d_D * D) / 2.0
    root_z = [pt[2] for pt in sections_points[0]]
    z_min_cq = min(root_z) - 0.05 * D
    z_max_cq = max(root_z) + 0.05 * D

    hub = cq.Workplane("XY").workplane(offset=z_min_cq).circle(R_hub_cq).extrude(z_max_cq - z_min_cq)

    # Union to create a single continuous enclosed body
    propeller = propeller.union(hub)

    try:
        # Attempt to fillet the intersection edges between blades and hub
        # We select edges whose center points sit exactly on the hub radius
        class RootIntersectionSelector(cq.Selector):
            def filter(self, objectList):
                res = []
                for o in objectList:
                    if type(o) == cq.Edge:
                        # Check midpoint of edge
                        pt = o.positionAt(0.5)
                        rad = (pt.x**2 + pt.y**2)**0.5
                        if abs(rad - R_hub_cq) < 1e-2: # near the hub surface
                            res.append(o)
                return res

        fillet_radius = 0.015 * D # standard proportional fillet
        propeller = propeller.edges(RootIntersectionSelector()).fillet(fillet_radius)
    except Exception as e:
        print(f"Note: Could not calculate fillet mesh. Proceeding with sharp intersections. ({e})")

    cq.exporters.export(propeller, save_path)


def write_obj(vertices, faces, save_path):
    with open(save_path, 'w') as f:
        f.write("# Wageningen B-Series Propeller Generator\n")
        for v in vertices:
            f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for face in faces:
            # OBJ uses 1-based indexing
            f.write(f"f {face[0]+1} {face[1]+1} {face[2]+1}\n")


def write_stl(vertices, faces, save_path):
    from stl import mesh
    prop_mesh = mesh.Mesh(np.zeros(faces.shape[0], dtype=mesh.Mesh.dtype))
    for i, f in enumerate(faces):
        for j in range(3):
            prop_mesh.vectors[i][j] = vertices[f[j], :]
    prop_mesh.save(save_path)
