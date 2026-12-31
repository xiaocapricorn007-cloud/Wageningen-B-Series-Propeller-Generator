"""Geometry and file export for Wageningen B-series propellers. No GUI code here."""
import numpy as np
from scipy.interpolate import CubicSpline


def blade_sections(D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial):
    """Points of one blade, shape (num_radial, 2 * num_points, 3), in metres.

    Each section runs along the face and then back along the back of the blade.
    """
    # 1. 1969/1975 4-Bladed B-Series Tabular Constants (r/R from 0.2 to 1.0)
    r_R_base = np.array([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    c_r_const_base = np.array([1.662, 1.882, 2.050, 2.152, 2.187, 2.144, 1.970, 1.582, 0.0])
    a_r_c_r_base = np.array([0.617, 0.613, 0.601, 0.586, 0.561, 0.524, 0.463, 0.351, 0.0])
    t_r_D_base = np.array([0.0366, 0.0324, 0.0282, 0.0240, 0.0198, 0.0156, 0.0114, 0.0072, 0.0030])

    # Smooth interpolation of the radial parameters to create many slices
    cs_c = CubicSpline(r_R_base, c_r_const_base)
    cs_a = CubicSpline(r_R_base, a_r_c_r_base)
    cs_t = CubicSpline(r_R_base, t_r_D_base)

    # Stop at 0.99 to prevent zero-chord tip issues during 3D modeling
    # Start at d_D * 0.90 so the blade penetrates the custom hub for a perfect solid union
    r_R = np.linspace(d_D * 0.90, 0.99, num_radial)
    c_r_const = cs_c(r_R)
    a_r_c_r = cs_a(r_R)
    t_r_D = cs_t(r_R)

    # Non-dimensional chord points P
    P_raw = np.array([1.0, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.2, 0.0,
                      -0.2, -0.4, -0.5, -0.6, -0.7, -0.8, -0.9, -0.95, -1.0])

    # 1975 V1 (Face) and V2 (Back) standard multipliers approximation for continuous airfoil
    V1_base = np.array([0.0, 0.015, 0.03, 0.06, 0.08, 0.1, 0.11, 0.11, 0.08, 0.0,
                        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    V2_base = np.array([0.0, 0.14, 0.26, 0.45, 0.60, 0.72, 0.81, 0.88, 0.97, 1.0,
                        0.94, 0.84, 0.75, 0.64, 0.51, 0.35, 0.18, 0.09, 0.0])

    rake_rad = np.radians(rake_deg)

    sections_points = []

    # Process each radial section
    for i in range(len(r_R)):
        r = r_R[i] * (D / 2.0)
        chord = c_r_const[i] * D * (Ae_Ao / Z)
        t_max = t_r_D[i] * D
        pitch = P_D * D
        pitch_angle = np.arctan(pitch / (2 * np.pi * r))
        rake_offset = (r - (0.2 * D / 2.0)) * np.tan(rake_rad)

        P_smooth = np.linspace(1.0, -1.0, num_points)
        cs_V1 = CubicSpline(P_raw[::-1], V1_base[::-1])
        cs_V2 = CubicSpline(P_raw[::-1], V2_base[::-1])
        V1_smooth = cs_V1(P_smooth)
        V2_smooth = cs_V2(P_smooth)

        y_face = V1_smooth * t_max
        y_back = (V1_smooth + V2_smooth) * t_max
        s_dist = (P_smooth * (chord / 2.0)) - ((a_r_c_r[i] - 0.5) * chord)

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
