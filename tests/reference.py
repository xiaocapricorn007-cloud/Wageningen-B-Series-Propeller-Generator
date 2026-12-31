"""Published B-series values and tools that measure a blade from its points alone."""
import csv
import os

import numpy as np

HERE = os.path.dirname(__file__)


def _load():
    geom, v = {"3": [], "4-7": []}, {"V1": {}, "V2": {}}
    with open(os.path.join(HERE, "published_tables.csv")) as f:
        for row in csv.reader(line for line in f if not line.startswith("#")):
            if row[0].startswith("geom"):
                geom[row[0][5:]].append([float(x) for x in row[1:]])
            else:
                v[row[0]][(float(row[1]), float(row[2]))] = float(row[3])
    return {k: np.array(a) for k, a in geom.items()}, v


GEOM, V = _load()


def geom_for(Z):
    return GEOM["3"] if Z == 3 else GEOM["4-7"]


def published_v(name, r_R):
    """P and value at a tabulated radius. Above the last printed row the row '0.7-1.0' or '0.9-1.0' applies."""
    rows = sorted({r for r, _ in V[name] if r <= r_R + 1e-9})
    pts = sorted((p, x) for (r, p), x in V[name].items() if r == rows[-1])
    return np.array(pts).T


def measure(section):
    """Unroll one section from its cylinder and measure it in the frame of its own pitch line.

    The pitch line touches the face at the point of maximum thickness (V1 = 0 around P = 0),
    so its angle is the slope of the face there. The section must have an odd number of points
    per side. Nothing here uses the generator's inputs.
    """
    n = len(section) // 2
    r = np.hypot(section[:, 0], section[:, 1])
    s = np.unwrap(np.arctan2(section[:, 1], section[:, 0])) * r
    z = section[:, 2]
    mid = n // 2
    face, back = slice(0, n), slice(2 * n - 1, n - 1, -1)
    # second-order slope from each side of P = 0, because the point spacing differs on the two sides
    dz, ds = ([3 * q[mid] - 4 * q[mid + k] + q[mid + 2 * k] for k in (1, -1)] for q in (z, s))
    phi = np.arctan(np.mean([dz[0] / ds[0], dz[1] / ds[1]]))
    # x along the pitch line, y normal to it, origin on the pitch line at theta = 0
    x = s * np.cos(phi) + z * np.sin(phi)
    y = -s * np.sin(phi) + z * np.cos(phi)
    z0 = y[mid] / np.cos(phi)          # height at which the pitch line crosses theta = 0
    x, y = x - z0 * np.sin(phi), y - y[mid]
    xf, yf, xb, yb = x[face], y[face], x[back], y[back]
    thick = yb - yf
    k = int(np.argmax(thick))
    lead = int(np.argmax(xf))
    return dict(r=r.mean(), r_spread=np.ptp(r), pitch=2 * np.pi * r.mean() * np.tan(phi),
                chord=np.ptp(xf), le_to_generator=xf[lead], le_to_max_t=xf[lead] - xf[k],
                t_max=thick[k], z_generator=z0, xf=xf, yf=yf, yb=yb, area=abs(np.trapezoid(thick, xf)))
