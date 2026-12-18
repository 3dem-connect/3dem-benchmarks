#!/usr/bin/env python3
"""
Write geometry/surfaces.geo and geometry/volumes.geo (built-in Gmsh kernel).

Domain [-L, L]^3. Ground z = 0. Physical volumes: 1 Air, 2 Earth, 3 Core
(|x|, |y| <= P, z >= -P).
"""
import argparse
import os

import secret as s

L, P = 40e3, 8e3
SURVEY = 2100.0

p = argparse.ArgumentParser()
p.add_argument("-h0", type=float, default=60.0, help="Element size in the survey area (m)")
p.add_argument("-growth", type=float, default=0.2, help="Element size increase per metre")
a = p.parse_args()

pts, lines, text = {}, {}, []
nsurf = 0


def point(c):
    if c not in pts:
        pts[c] = len(pts) + 1
        text.append(f"Point({pts[c]}) = {{{c[0]:.0f}, {c[1]:.0f}, {c[2]:.0f}}};")
    return pts[c]


def line(i, j):
    k = (min(i, j), max(i, j))
    if k not in lines:
        lines[k] = len(lines) + 1
        text.append(f"Line({lines[k]}) = {{{k[0]}, {k[1]}}};")
    return lines[k] if i < j else -lines[k]


def surface(*polygons):
    global nsurf
    nsurf += 1
    loops = []
    for n, poly in enumerate(polygons):
        ids = [point(c) for c in poly]
        edges = [line(ids[i], ids[(i + 1) % len(ids)]) for i in range(len(ids))]
        loops.append(10 * nsurf + n)
        text.append(f"Curve Loop({loops[-1]}) = {{{', '.join(map(str, edges))}}};")
    text.append(f"Plane Surface({nsurf}) = {{{', '.join(map(str, loops))}}};")
    return nsurf


def square(h, z):
    return [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)]


def sides(h, z0, z1):
    q, r = square(h, z0), square(h, z1)
    return [surface([q[i], q[(i + 1) % 4], r[(i + 1) % 4], r[i]]) for i in range(4)]


core_ground = surface(square(P, 0.0))          # surface 1: displaced by make_mesh.py
ground = surface(square(L, 0.0), square(P, 0.0))
air = [surface(square(L, L))] + sides(L, 0.0, L) + [ground, core_ground]
core = sides(P, -P, 0.0) + [surface(square(P, -P))]
earth = [surface(square(L, -L))] + sides(L, -L, 0.0) + [ground] + core
core = core + [core_ground]

T = 40e3
size = f"""
Field[1] = Box;
Field[1].VIn = {a.h0:g};
Field[1].VOut = {a.h0 + a.growth * T:g};
Field[1].XMin = {-SURVEY:g}; Field[1].XMax = {SURVEY:g};
Field[1].YMin = {-SURVEY:g}; Field[1].YMax = {SURVEY:g};
Field[1].ZMin = -100; Field[1].ZMax = 50;
Field[1].Thickness = {T:g};
Background Field = 1;
Mesh.MeshSizeExtendFromBoundary = 0;
Mesh.MeshSizeFromPoints = 0;
Mesh.MeshSizeFromCurvature = 0;
Mesh.MshFileVersion = 2.2;
"""
os.makedirs(os.path.join(s.CASE, "geometry"), exist_ok=True)
with open(os.path.join(s.CASE, "geometry", "surfaces.geo"), "w") as f:
    f.write("\n".join(text) + "\n" + size)
with open(os.path.join(s.CASE, "geometry", "volumes.geo"), "w") as f:
    for tag, (name, faces) in enumerate((("Air", air), ("Earth", earth), ("Core", core)), start=1):
        f.write(f"Surface Loop({tag}) = {{{', '.join(map(str, faces))}}};\nVolume({tag}) = {{{tag}}};\n"
                f'Physical Volume("{name}", {tag}) = {{{tag}}};\n')
    f.write(size)
