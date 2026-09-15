# Wageningen B-Series Propeller Generator

A Python tool with a Graphical User Interface (GUI) to generate the geometry of the Wageningen B-Series marine propellers based on the 1975 polynomial data by Oosterveld and van Oossanen.

## Features
- **Interactive GUI**: Built-in interface to easily tweak propeller parameters.
- **Adjustable Parameters**: Diameter, Pitch/Diameter Ratio (P/D), Expanded Area Ratio (Ae/Ao), Rake Angle, and smoothing points.
- **Point Cloud Export (.txt)**: Generates a 3D point cloud of the airfoil sections that can be directly imported into CAD software like SolidWorks as XYZ curves.
- **STL Export**: Automatically triangulates the geometry and exports a closed, solid multi-blade `.stl` file suitable for 3D printing and CFD simulations.
- **3D Viewer**: Preview the blade geometry in a 3D interactive plot using Matplotlib directly inside the app.

## Installation

1. Ensure you have Python 3.8+ installed.
2. Install the required dependencies:
   ```bash
   pip install numpy scipy matplotlib numpy-stl
   ```

## Usage

Run the Python script to open the generator:
```bash
python BSeries_Generator.py
```

### GUI Options
1. **Generate XYZ (.txt)**: Outputs a `Propeller_Coordinates.txt` file containing the points of a single blade.
2. **Export Full Propeller (.stl)**: Creates a `Wageningen_Propeller.stl` file with all the blades rendered and capped.
3. **View 3D Model**: Opens an interactive Matplotlib 3D window to inspect the blade shape.

## CAD Import Instructions (SolidWorks)
If you wish to use the `.txt` point cloud instead of the `.stl` file for precise lofting in SolidWorks:
1. Go to **Insert > Curve > Curve Through XYZ Points**.
2. Select the generated `Propeller_Coordinates.txt` file.
3. The generator inherently handles the pressure face and suction face in a continuous loop to prevent loft twisting.

## Acknowledgements
Geometry logic is derived from the standard tables and dimensional constants established for the B-series marine propellers in 1969/1975.
