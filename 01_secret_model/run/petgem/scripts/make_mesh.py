#!/usr/bin/env python3
"""
Mesh of one ground model, and the receivers and transmitters on it.

    python3 scripts/make_mesh.py flat|topo

topo: DEM within 3.5 km of the origin, tapered to z = 0 at 7 km.

Output: outputs/<model>.msh, outputs/receivers_<model>.txt,
        outputs/sources_<model>.txt
"""
import os
import subprocess
import sys

import numpy as np

import secret as s

DEPTH = 1.0              # receivers and wires below the mesh surface (m)
TAPER = (3500.0, 7000.0)


def ground(x, y):
    r = np.maximum(abs(x), abs(y))
    w = 0.5 * (1 + np.cos(np.pi * np.clip((r - TAPER[0]) / (TAPER[1] - TAPER[0]), 0, 1)))
    z = np.zeros(x.shape)
    z[w > 0] = w[w > 0] * (s.Dem()(x[w > 0], y[w > 0]) - s.Z0)
    return z


def read_msh(path):
    lines = open(path).read().split("\n")
    i = lines.index("$Nodes")
    n = int(lines[i + 1])
    nodes = np.array([line.split() for line in lines[i + 2:i + 2 + n]], dtype=float)
    j = lines.index("$Elements")
    m = int(lines[j + 1])
    rows = [line.split() for line in lines[j + 2:j + 2 + m]]
    tri = np.array([[int(r[4])] + [int(v) for v in r[-3:]] for r in rows if r[1] == "2"])
    return lines, i, nodes, tri


def surface_z(xy, nodes, tri):
    """Height of the triangulated ground at the points xy."""
    pos = {int(k): p for k, p in enumerate(nodes[:, 0])}
    inv = {int(v): k for k, v in pos.items()}
    t = np.vectorize(inv.get)(tri[:, 1:])
    P = nodes[t, 1:]
    a, u, v = P[:, 0], P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    z = np.empty(len(xy))
    for k, q in enumerate(xy):
        d = q - a[:, :2]
        b = (d[:, 0] * v[:, 1] - d[:, 1] * v[:, 0]) / det
        c = (u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0]) / det
        hit = np.argmax(np.minimum(np.minimum(b, c), 1 - b - c))
        assert min(b[hit], c[hit], 1 - b[hit] - c[hit]) > -1e-6
        z[k] = a[hit, 2] + b[hit] * u[hit, 2] + c[hit] * v[hit, 2]
    return z


def gmsh(args, log):
    with open(log, "w") as f:
        subprocess.run(["gmsh", *args], stdout=f, stderr=subprocess.STDOUT, check=True)
    assert "Error" not in open(log).read(), log


def main(model):
    geo = os.path.join(s.CASE, "geometry")
    surf, out = os.path.join(s.OUT, f"_surfaces_{model}.msh"), os.path.join(s.OUT, f"{model}.msh")
    gmsh(["-2", os.path.join(geo, "surfaces.geo"), "-o", surf], surf + ".log")
    lines, i, nodes, tri = read_msh(surf)
    tri = tri[tri[:, 0] == 1]
    if model == "topo":
        on = np.isin(nodes[:, 0], tri[:, 1:]) & (abs(nodes[:, 1:3]).max(axis=1) < TAPER[1])
        nodes[on, 3] = ground(nodes[on, 1], nodes[on, 2])
        lines[i + 2:i + 2 + len(nodes)] = [f"{int(k)} {x:.9g} {y:.9g} {z:.9g}" for k, x, y, z in nodes]
        with open(surf, "w") as f:
            f.write("\n".join(lines))
    both = os.path.join(s.OUT, f"_volumes_{model}.geo")
    with open(both, "w") as f:
        f.write(f'Merge "{surf}";\n' + open(os.path.join(geo, "volumes.geo")).read())
    gmsh(["-3", both, "-o", out], out + ".log")

    _, rx, _ = s.read_emdata("csem/csem_noisy_v1.zip")
    xy = rx[:, :2] - [s.E0, s.N0]
    z = surface_z(xy, nodes, tri)
    np.savetxt(os.path.join(s.OUT, f"receivers_{model}.txt"), np.column_stack([xy, z - DEPTH]), fmt="%.3f")
    if model == "topo":
        d = z - (rx[:, 2] + 1.0 - s.Z0)
        print(f"mesh ground minus station ground: mean {d.mean():.2f} m, max {abs(d).max():.2f} m")
    rows = []
    for f in s.FREQUENCIES:
        for t, w in enumerate(s.read_wires(), start=1):
            if f == s.FREQUENCIES[0]:
                zw = surface_z(w[:, :2], nodes, tri) - DEPTH
                rows.append(np.column_stack([w[:, :2], zw]))
    with open(os.path.join(s.OUT, f"sources_{model}.txt"), "w") as fo:
        fo.write("# freq x y z current length dip azimuth transmitter type\n")
        for f in s.FREQUENCIES:
            for t, v in enumerate(rows, start=1):
                d = np.diff(v, axis=0)
                n = np.linalg.norm(d, axis=1)
                dip, az = np.degrees(np.arcsin(d[:, 2] / n)), np.degrees(np.arctan2(d[:, 1], d[:, 0]))
                for c, ln, q, b in zip(0.5 * (v[1:] + v[:-1]), n, dip, az):
                    fo.write(f"{f:g} {c[0]:.4f} {c[1]:.4f} {c[2]:.4f} 1 {ln:.5f} {q:.5f} {b:.5f} {t} wire\n")
    tets = sum(1 for r in open(out) if r.count(" ") > 6 and r.split()[1] == "4")
    print(f"outputs/{model}.msh: {tets} tetrahedra, {len(tri)} ground triangles")


if __name__ == "__main__":
    main(sys.argv[1])
