# Wageningen B-Series Propeller Generator

A Python tool with a Graphical User Interface (GUI) to generate the geometry of the Wageningen B-Series marine propellers, based on the 1975 geometry tables by Oosterveld and van Oossanen.

![The app window next to its 3D viewer with a four-blade propeller](docs/app.png)

## The problem
The B-series is one of the most used families of ship propellers. Its shape is not given as a drawing or a CAD file. It is given as tables: chord, skew and thickness at nine radii, and more than 400 numbers for the shape of the sections. To print, mesh or simulate one of these propellers, somebody has to turn the tables into a closed solid. It is easy to get a sign or a unit wrong, and the result still looks like a propeller.

## Features
- **Interactive GUI**: Built-in interface to easily tweak propeller parameters. Wrong input gives a message that names the field.
- **Adjustable Parameters**: Diameter, number of blades (2 to 7), Pitch/Diameter Ratio (P/D), Expanded Area Ratio (Ae/Ao), Rake Angle, Hub/Diameter Ratio, and smoothing points.
- **STL and OBJ Export**: The blades and the hub are joined into one closed surface with outward normals.
- **STEP Export**: One NURBS solid for CAD programs. This needs CadQuery.
- **Point Cloud Export (.txt)**: The points of the sections of one blade as X, Y, Z columns.
- **3D Viewer**: Preview the propeller in a 3D interactive plot using Matplotlib directly inside the app.

![A B4-70 propeller rendered from the exported STL file](docs/b4-70.png)

## Installation

1. Install Python 3. The project was tested with Python 3.11 on Windows 11.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Only for STEP export, which is a large download:
   ```bash
   pip install cadquery
   ```

## Usage

Run the Python script to open the generator:
```bash
python BSeries_Generator.py
```

### GUI Options
1. **Generate XYZ (.txt)**: Saves the points of a single blade.
2. **Export 3D CAD (.stl / .obj / .step)**: Saves the full propeller. Pick the format in the save dialog. STEP takes from a few seconds to a few minutes.
3. **View 3D Model**: Opens an interactive Matplotlib 3D window to inspect the shape. The preview uses fewer points than the export.

### Without the GUI
```python
import bseries_geometry as g
# path, D, Z, P/D, Ae/Ao, rake, d/D, chord points, radial slices
g.export_model("propeller.stl", 0.25, 5, 1.0, 0.75, 15, 0.18, 100, 40)
```

### Units and axes
- STL, OBJ and TXT are in **metres**. These formats do not store a unit, and most slicers assume millimetres, so scale by 1000 before printing.
- STEP is in **millimetres**, and the file says so.
- Z is the shaft axis and points in the direction of travel. The propeller is right-handed. Positive rake leans the blades aft, to -Z.

## How it works
- `bseries_geometry.py` holds the tables and all the geometry. `BSeries_Generator.py` holds the window.
- Each section is built on its pitch line from the published V1 and V2 values, then wrapped onto a cylinder.
- Chord, skew and thickness are interpolated between the published radii. Between 0.9 R and the tip there are no published values, so the outline follows a square root to zero, which gives a round tip.
- The blade root goes into the hub to 0.9 of the hub radius. `manifold3d` then joins all bodies, so nothing is left inside.

## Tests
```bash
pip install -r requirements-dev.txt
python -m pytest
```
The tests measure the generated points and the exported files, and compare them with the published tables or a separate calculation. The run takes about two minutes, mostly for STEP. The STEP tests are skipped if CadQuery is missing.

| Check | Result |
|---|---|
| Pitch, chord, thickness, skew and position of maximum thickness, at every table radius | match the request or the 1975 table |
| Face and back of the sections at 11 radii | match tables 2 and 3 within 0.2 % of the maximum thickness |
| Area of the chords against the requested Ae/Ao | 0.1 % high for 4 to 7 blades, 0.4 % high for 3 blades |
| STL and OBJ for five designs, 2 to 7 blades | one closed solid, no overlaps, no zero-area triangles |
| Volume at the default resolution | blade volume within 0.03 % of a much finer mesh |
| STEP against STL, for two designs | one valid solid, surfaces within 0.1 % of the diameter |

![Generated sections with the published points on top](docs/sections.png)

## Limits
- The pitch is constant along the radius. Carlton notes that the original four-blade propellers have a reduced pitch near the root. This is not modelled.
- The leading and trailing edges are sharp, with zero thickness. The 1975 paper leaves the edge thickness to the designer. Thicken the edges before you make a real part, and expect to refine the mesh there for CFD.
- There is no fillet between the blades and the hub, and the hub is a plain cylinder without a shaft hole.
- The paper has no table for two blades. The three-blade outline is used instead, and the app says so.
- The tables start at 0.2 R (0.15 R for the section shape). Closer to the shaft, the values are extrapolated.
- This tool makes geometry only. It does not calculate thrust or torque.

## CAD Import Instructions (SolidWorks)
The STEP file is the easy way: open it as a part. If you wish to use the `.txt` points for your own loft:
1. The file has all the sections of one blade in one list, from root to tip. Each section has 2 x "Chord Points" lines: along the face, then back along the back. Split it into one file per section, because SolidWorks makes one curve from each file.
2. Go to **Insert > Curve > Curve Through XYZ Points** and select a file. Use a document in metres.
3. The sections stop at 0.998 of the radius, just before the chord becomes zero.

I have not tested these steps in SolidWorks. The file layout follows its help page.

## Acknowledgements
- M.W.C. Oosterveld and P. van Oossanen, "Further Computer-Analyzed Data of the Wageningen B-Screw Series", International Shipbuilding Progress, vol. 22, no. 251, July 1975. Tables 1 to 3 are the source of every number used here.
- J.S. Carlton, "Marine Propellers and Propulsion", 2nd edition, 2007, Table 6.5. Used as a second source. It differs from the paper in one value (V2 at 0.3 R, P = +0.4: 0.8020 in the book, 0.8920 in the paper). The paper's value fits its neighbours and is used here.
