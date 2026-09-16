import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
from scipy.interpolate import CubicSpline
import os
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from stl import mesh
import logging

# Suppress Windows Font Cache warnings from Matplotlib
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
import matplotlib as mpl
mpl.rcParams['font.family'] = 'sans-serif'
mpl.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']

class BSeriesGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Wageningen B-Series 3D Generator (1975 Polynomials)")
        self.root.geometry("450x480")
        
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Title Label
        ttk.Label(root, text="B4-70 Propeller Geometry Generator", font=('Helvetica', 14, 'bold')).pack(pady=10)
        
        # Input Frame
        input_frame = ttk.Frame(root)
        input_frame.pack(pady=10, padx=20, fill='x')
        
        # Default Parameters based on B4-70 validation case
        self.params = {
            "Diameter (m)": tk.StringVar(value="0.11925"),
            "Number of Blades (Z)": tk.StringVar(value="4"),
            "Pitch/Diameter (P/D)": tk.StringVar(value="1.013"),
            "Expanded Area Ratio (Ae/Ao)": tk.StringVar(value="0.695"),
            "Rake Angle (deg)": tk.StringVar(value="15.0"),
            "Hub/Diameter Ratio (d/D)": tk.StringVar(value="0.20"),
            "Chord Points (per slice)": tk.StringVar(value="100"),
            "Radial Slices (smoothness)": tk.StringVar(value="40")
        }
        
        # Create input fields dynamically
        for idx, (label_text, var) in enumerate(self.params.items()):
            ttk.Label(input_frame, text=label_text).grid(row=idx, column=0, sticky='w', pady=5)
            ttk.Entry(input_frame, textvariable=var, width=15).grid(row=idx, column=1, sticky='e', pady=5)
            
        # Button Frame
        btn_frame = ttk.Frame(root)
        btn_frame.pack(pady=10)
        
        # Generate TXT Button
        ttk.Button(btn_frame, text="Generate XYZ (.txt)", command=lambda: self.generate_geometry(export_txt=True)).grid(row=0, column=0, padx=5, pady=5)
        # Generate STL Button
        ttk.Button(btn_frame, text="Export 3D CAD (.stl / .obj / .step)", command=lambda: self.generate_geometry(export_stl=True)).grid(row=0, column=1, padx=5, pady=5)
        # View 3D Button
        ttk.Button(btn_frame, text="View 3D Model", command=lambda: self.generate_geometry(view_3d=True)).grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky='we')
        
        # Status Label
        self.status_label = ttk.Label(root, text="Ready.", foreground="blue")
        self.status_label.pack(pady=5)

    def generate_geometry(self, export_txt=False, export_stl=False, view_3d=False):
        try:
            self.status_label.config(text="Generating...", foreground="orange")
            self.root.update()
            
            # Fetch inputs
            D = float(self.params["Diameter (m)"].get())
            Z = int(self.params["Number of Blades (Z)"].get())
            P_D = float(self.params["Pitch/Diameter (P/D)"].get())
            Ae_Ao = float(self.params["Expanded Area Ratio (Ae/Ao)"].get())
            rake_deg = float(self.params["Rake Angle (deg)"].get())
            d_D = float(self.params.get("Hub/Diameter Ratio (d/D)", tk.StringVar(value="0.20")).get())
            num_points = int(self.params["Chord Points (per slice)"].get())
            num_radial = int(self.params["Radial Slices (smoothness)"].get())
            
            # Downsample for 3D Viewer to prevent matplotlib lag
            if view_3d and not export_stl:
                num_points = min(num_points, 30)
                num_radial = min(num_radial, 15)
                self.status_label.config(text="Generating low-res preview mesh...", foreground="orange")
                self.root.update()
            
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
            output_lines = ["X\tY\tZ"]
            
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
                    output_lines.append(f"{x:.6f}\t{y:.6f}\t{z:.6f}")
                # Back
                for j in range(num_points - 1, -1, -1):
                    axial_b = s_dist[j] * np.sin(pitch_angle) + y_back[j] * np.cos(pitch_angle) + rake_offset
                    tangential_b = s_dist[j] * np.cos(pitch_angle) - y_back[j] * np.sin(pitch_angle)
                    theta_b = tangential_b / r
                    x, y, z = r * np.cos(theta_b), r * np.sin(theta_b), axial_b
                    current_section.append([x, y, z])
                    output_lines.append(f"{x:.6f}\t{y:.6f}\t{z:.6f}")
                
                sections_points.append(current_section)

            sections_points = np.array(sections_points)

            if export_txt:
                save_path = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
                    initialfile="Propeller_Coordinates.txt",
                    title="Save Propeller Coordinates As"
                )
                if not save_path:
                    self.status_label.config(text="Save cancelled.", foreground="blue")
                    return
                with open(save_path, "w") as file:
                    file.write("\n".join(output_lines))
                self.status_label.config(text=f"TXT Saved: {save_path}", foreground="green")
                messagebox.showinfo("Success", "3D Point cloud (.txt) generated!")
            
            if export_stl or view_3d:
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

                if export_stl:
                    save_path = filedialog.asksaveasfilename(
                        defaultextension=".stl",
                        filetypes=[("STL Files", "*.stl"), ("Wavefront OBJ", "*.obj"), ("STEP CAD Files", "*.step"), ("All Files", "*.*")],
                        initialfile="Wageningen_Propeller",
                        title="Save Propeller Model As"
                    )
                    if not save_path:
                        self.status_label.config(text="Save cancelled.", foreground="blue")
                        return
                        
                    if save_path.lower().endswith('.step'):
                        self.status_label.config(text="Building solid NURBS model (this may take a minute)...", foreground="orange")
                        self.root.update()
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
                        
                    elif save_path.lower().endswith('.obj'):
                        # Export Wavefront OBJ
                        with open(save_path, 'w') as f:
                            f.write("# Wageningen B-Series Propeller Generator\n")
                            for v in vertices:
                                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
                            for face in faces:
                                # OBJ uses 1-based indexing
                                f.write(f"f {face[0]+1} {face[1]+1} {face[2]+1}\n")
                    else:
                        # Export STL (default)
                        prop_mesh = mesh.Mesh(np.zeros(faces.shape[0], dtype=mesh.Mesh.dtype))
                        for i, f in enumerate(faces):
                            for j in range(3):
                                prop_mesh.vectors[i][j] = vertices[f[j], :]
                        prop_mesh.save(save_path)
                        
                    self.status_label.config(text=f"Mesh Saved: {save_path}", foreground="green")
                    messagebox.showinfo("Success", f"Full {Z}-blade 3D Mesh saved successfully!")

                if view_3d:
                    self.status_label.config(text="Opening 3D Viewer...", foreground="green")
                    fig = plt.figure("Propeller 3D View (Full Assembly)")
                    ax = fig.add_subplot(111, projection='3d')
                    ax.plot_trisurf(vertices[:, 0], vertices[:, 1], vertices[:, 2], triangles=faces, cmap='viridis', edgecolor='none')
                    
                    # Set equal axis limits for proper proportion
                    max_range = np.array([vertices[:, 0].max()-vertices[:, 0].min(), 
                                          vertices[:, 1].max()-vertices[:, 1].min(), 
                                          vertices[:, 2].max()-vertices[:, 2].min()]).max() / 2.0
                    mid_x = (vertices[:, 0].max()+vertices[:, 0].min()) * 0.5
                    mid_y = (vertices[:, 1].max()+vertices[:, 1].min()) * 0.5
                    mid_z = (vertices[:, 2].max()+vertices[:, 2].min()) * 0.5
                    ax.set_xlim(mid_x - max_range, mid_x + max_range)
                    ax.set_ylim(mid_y - max_range, mid_y + max_range)
                    ax.set_zlim(mid_z - max_range, mid_z + max_range)
                    
                    ax.set_xlabel('X')
                    ax.set_ylabel('Y')
                    ax.set_zlabel('Z (Axial)')
                    plt.show()
                    self.status_label.config(text="Ready.", foreground="blue")
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.status_label.config(text="Error generating geometry.", foreground="red")
            messagebox.showerror("Error", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = BSeriesGeneratorApp(root)
    root.mainloop()
