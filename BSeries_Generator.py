import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
from scipy.interpolate import CubicSpline
import os
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from stl import mesh

class BSeriesGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Wageningen B-Series 3D Generator (1975 Polynomials)")
        self.root.geometry("450x450")
        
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
            "Smoothing Points (per slice)": tk.StringVar(value="200")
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
        ttk.Button(btn_frame, text="Export Full Propeller (.stl)", command=lambda: self.generate_geometry(export_stl=True)).grid(row=0, column=1, padx=5, pady=5)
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
            num_points = int(self.params["Smoothing Points (per slice)"].get())
            
            # 1. 1969/1975 4-Bladed B-Series Tabular Constants (r/R from 0.2 to 1.0)
            r_R = np.array([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
            c_r_const = np.array([1.662, 1.882, 2.050, 2.152, 2.187, 2.144, 1.970, 1.582, 0.0])
            a_r_c_r = np.array([0.617, 0.613, 0.601, 0.586, 0.561, 0.524, 0.463, 0.351, 0.0])
            t_r_D = np.array([0.0366, 0.0324, 0.0282, 0.0240, 0.0198, 0.0156, 0.0114, 0.0072, 0.0030])
            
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
            for i in range(len(r_R) - 1): # Skip the absolute tip (1.0)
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
                save_path = os.path.join(os.getcwd(), "Propeller_Coordinates.txt")
                with open(save_path, "w") as file:
                    file.write("\n".join(output_lines))
                self.status_label.config(text=f"TXT Saved: {save_path}", foreground="green")
                messagebox.showinfo("Success", "3D Point cloud (.txt) generated!")
            
            if export_stl or view_3d:
                # Triangulate
                vertices = []
                faces = []
                v_idx = 0
                
                # Generate full propeller geometry
                Z_rot = Z if export_stl else 1 # View just 1 blade for speed, export all for STL
                
                for blade in range(Z_rot):
                    angle = blade * (2 * np.pi / Z)
                    c_a, s_a = np.cos(angle), np.sin(angle)
                    
                    # Store start vertex index for this blade
                    blade_start_idx = v_idx
                    
                    # Add all vertices for this blade
                    for sec in sections_points:
                        for pt in sec:
                            x_rot = pt[0] * c_a - pt[1] * s_a
                            y_rot = pt[0] * s_a + pt[1] * c_a
                            vertices.append([x_rot, y_rot, pt[2]])
                            v_idx += 1
                            
                    num_sec = len(sections_points)
                    pts_per_sec = len(sections_points[0])
                    
                    # Create faces (triangles) between sections
                    for i in range(num_sec - 1):
                        for j in range(pts_per_sec):
                            j_next = (j + 1) % pts_per_sec
                            
                            p1 = blade_start_idx + i * pts_per_sec + j
                            p2 = blade_start_idx + i * pts_per_sec + j_next
                            p3 = blade_start_idx + (i + 1) * pts_per_sec + j
                            p4 = blade_start_idx + (i + 1) * pts_per_sec + j_next
                            
                            faces.append([p1, p2, p3])
                            faces.append([p2, p4, p3])
                            
                    # Optional: Cap root and tip by connecting to centroid
                    # Root
                    root_centroid_idx = v_idx
                    r_cent = np.mean([vertices[blade_start_idx + j] for j in range(pts_per_sec)], axis=0)
                    vertices.append(r_cent)
                    v_idx += 1
                    for j in range(pts_per_sec):
                        faces.append([root_centroid_idx, blade_start_idx + (j+1)%pts_per_sec, blade_start_idx + j])
                    
                    # Tip
                    tip_start = blade_start_idx + (num_sec - 1) * pts_per_sec
                    tip_centroid_idx = v_idx
                    t_cent = np.mean([vertices[tip_start + j] for j in range(pts_per_sec)], axis=0)
                    vertices.append(t_cent)
                    v_idx += 1
                    for j in range(pts_per_sec):
                        faces.append([tip_centroid_idx, tip_start + j, tip_start + (j+1)%pts_per_sec])
                
                vertices = np.array(vertices)
                faces = np.array(faces)

                if export_stl:
                    prop_mesh = mesh.Mesh(np.zeros(faces.shape[0], dtype=mesh.Mesh.dtype))
                    for i, f in enumerate(faces):
                        for j in range(3):
                            prop_mesh.vectors[i][j] = vertices[f[j], :]
                    stl_path = os.path.join(os.getcwd(), "Wageningen_Propeller.stl")
                    prop_mesh.save(stl_path)
                    self.status_label.config(text=f"STL Saved: {stl_path}", foreground="green")
                    messagebox.showinfo("Success", f"Full {Z}-blade STL saved successfully!")

                if view_3d:
                    self.status_label.config(text="Opening 3D Viewer...", foreground="green")
                    fig = plt.figure("Propeller 3D View")
                    ax = fig.add_subplot(111, projection='3d')
                    ax.plot_trisurf(vertices[:, 0], vertices[:, 1], vertices[:, 2], triangles=faces, cmap='viridis', edgecolor='none')
                    ax.set_xlabel('X')
                    ax.set_ylabel('Y')
                    ax.set_zlabel('Z (Axial)')
                    ax.set_aspect('equal')
                    plt.show()
            
        except Exception as e:
            self.status_label.config(text="Error generating geometry.", foreground="red")
            messagebox.showerror("Error", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = BSeriesGeneratorApp(root)
    root.mainloop()
