import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
import logging

import bseries_geometry as geometry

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
            
            sections_points = geometry.blade_sections(D, Z, P_D, Ae_Ao, rake_deg, d_D, num_points, num_radial)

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
                    file.write("\n".join(geometry.xyz_lines(sections_points)))
                self.status_label.config(text=f"TXT Saved: {save_path}", foreground="green")
                messagebox.showinfo("Success", "3D Point cloud (.txt) generated!")
            
            if export_stl or view_3d:
                vertices, faces = geometry.build_mesh(sections_points, D, Z, d_D)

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
                        geometry.write_step(sections_points, D, Z, d_D, save_path)
                    elif save_path.lower().endswith('.obj'):
                        geometry.write_obj(vertices, faces, save_path)
                    else:
                        # Export STL (default)
                        geometry.write_stl(vertices, faces, save_path)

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
