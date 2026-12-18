#!/usr/bin/env python3
# --------------------------------------------------------------------------
# write_results.py - PETGEM inversion models and responses of the secret model.
#
#   outputs/inv_<run>/snapshots/iter<N>_r<R>.vtu (last iteration)
#     -> 01_secret_model/inversion_results/petgem/<DATE>_<model>.vtu
#     -> 01_secret_model/inversion_results/petgem/<DATE>_<model>.xyz
#   outputs/inv_<run>/responses.h5 (predicted data of the last iteration)
#     -> 01_secret_model/inversion_results/petgem/<DATE>_<model>_responses.zip
#
# Coordinates: local survey frame (x east, y north, m), z = elevation (m).
# .vtu: subsurface tetrahedra, cell data rho (ohm-m).
# .xyz: rho on a regular grid (50 m in x and y, 25 m in z), points below ground.
# _responses.zip: edi (MT) or emdata (CSEM) files in the format, units and
# convention of the data, at the inverted frequencies, with the data errors.
#
# Usage (from 01_secret_model/run/petgem; needs meshio, scipy, h5py):
#   python3 scripts/write_results.py [-date DD_MM_YYYY] [-check]
#   -check: write the observed data with the same writers and compare them
#           with the data files.
# --------------------------------------------------------------------------
import argparse
import datetime
import glob
import os
import re
import tempfile
import zipfile

import h5py
import meshio
import numpy as np
from scipy.spatial import cKDTree

import convert_data as cd
import secret as s

MODELS = {"MT_start100": "mt_topo_256hz", "MT_start200": "mt_topo_256hz_rho200",
          "MT_start200_core": "box_mt_topo_256hz_rho200", "CSEM_start100": "csem_topo"}
DEST = os.path.abspath(os.path.join(s.CASE, "..", "..", "inversion_results", "petgem"))
AIR = 1e7


def last_snapshot(run):
    files = glob.glob(os.path.join(s.OUT, "inv_" + run, "snapshots", "iter*_r*.vtu"))
    it = {f: int(re.search(r"iter(\d+)_r", f).group(1)) for f in files}
    n = max(it.values())
    return sorted(f for f in files if it[f] == n)


def merge(pieces):
    pts, tets, rho, off = [], [], [], 0
    for f in pieces:
        m = meshio.read(f)
        r = m.cell_data["rho"][0]
        keep = r < AIR
        pts.append(m.points)
        tets.append(m.cells_dict["tetra"][keep] + off)
        rho.append(r[keep])
        off += len(m.points)
    pts = np.vstack(pts)
    tets = np.vstack(tets)
    used, inv = np.unique(tets, return_inverse=True)
    pts = pts[used] + [0.0, 0.0, s.Z0]
    return pts, inv.reshape(tets.shape), np.concatenate(rho)


def grid(pts, tets, rho):
    g = np.arange(-2500.0, 2501.0, 50.0)
    z = np.arange(700.0, -1001.0, -25.0)
    X, Y, Z = (a.ravel() for a in np.meshgrid(g, g, z, indexing="ij"))
    below = Z < s.Dem()(X, Y)
    X, Y, Z = X[below], Y[below], Z[below]
    c = pts[tets].mean(axis=1)
    return np.column_stack([X, Y, Z, rho[cKDTree(c).query(np.column_stack([X, Y, Z]))[1]]])


def predicted(run):
    with h5py.File(os.path.join(s.OUT, "inv_" + run, "responses.h5")) as h:
        return {k[10:]: h[k][..., 0] + 1j * h[k][..., 1] for k in h if k.startswith("predicted_")}


def edi_text(text, values, sel):
    """EDI text restricted to the frequency rows sel, with the blocks in values replaced."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        m = re.match(r">(\S+).*//\s*(\d+)\s*$", lines[i])
        if not m:
            out.append(re.sub(r"NFREQ=\d+", f"NFREQ={len(sel)}", lines[i]))
            i += 1
            continue
        j, v = i + 1, []
        while len(v) < int(m.group(2)):
            v += lines[j].split()
            j += 1
        v = values.get(m.group(1), np.array(v, dtype=float))[sel]
        out.append(lines[i][:m.start(2)] + str(len(sel)))
        out += ["".join(f"{x:15.6e}" for x in v[k:k + 6]) for k in range(0, len(v), 6)]
        i = j
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def write_edis(path, z):
    """z: {PETGEM component: [frequency, station]}, frequencies s.FREQUENCIES[:n]."""
    _, f, _, _ = s.read_edis(cd.MT_ARCHIVE)
    k = cd.rows_of(f)[:next(iter(z.values())).shape[0]]
    edis = sorted(s.member(cd.MT_ARCHIVE, ".edi"), key=lambda t: int(re.search(r"RX(\d+)", t[0]).group(1)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for st, (name, text) in enumerate(edis):
            values = {}
            for c, (q, w) in cd.MT_PAIRS.items():
                v = np.full(f.size, np.nan + 0j)
                v[k] = (z[c][:, st] / w).conj()
                x = ".EXP" if q[0] == "T" else ""
                values[q + "R" + x], values[q + "I" + x] = v.real, v.imag
            out.writestr(name, edi_text(text, values, np.sort(k)))


def write_emdata(path, e):
    """e: {PETGEM component: [frequency x transmitter, station]}, frequencies s.FREQUENCIES[:n]."""
    name, text = next(s.member(cd.CSEM_ARCHIVE, ".emdata"))
    f, rx, d = s.read_emdata(cd.CSEM_ARCHIVE)
    ntx = d["Ex"][0].shape[0]
    lines = text.splitlines()
    i = next(j for j, line in enumerate(lines) if line.startswith("# Data"))
    v = {}
    for c, (re_, im_) in s.CSEM_TYPES.items():
        a = e[c.replace("B", "H")]
        n = a.shape[0] // ntx
        full = np.full((ntx, f.size, len(rx)), np.nan + 0j)
        full[:, cd.rows_of(f)[:n]] = (a.reshape(n, ntx, -1).transpose(1, 0, 2) / (s.WIRE_LENGTH * cd.CSEM_SCALE[c])).conj()
        v[re_], v[im_] = (full, 0), (full, 1)
    rows = []
    for t, fq, tx, r, _, err in (line.split() for line in lines[i + 2:] if line.strip()):
        a, part = v[int(t)]
        x = a[int(tx) - 1, int(fq) - 1, int(r) - 1]
        if np.isfinite(x):
            rows.append(f"{int(t):5d}{int(fq):7d}{int(tx):6d}{int(r):7d} {(x.real, x.imag)[part]:15.8e} {err}")
    head = lines[:i] + [f"# Data:{len(rows):9d}", lines[i + 1]]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr(os.path.basename(path).replace("_responses.zip", ".emdata"), "\n".join(head + rows) + "\n")


def write_responses(path, kind, p):
    (write_edis if kind == "mt" else write_emdata)(path, p)
    data = cd.mt(path)[0] if kind == "mt" else cd.csem(path, mask=False)[0]
    s2 = n = 0
    with h5py.File(os.path.join(s.OUT, f"observed_{kind}.h5")) as h:
        for c, v in p.items():
            o, e, a = h[c][: len(v)], h[c + "_error"][: len(v)], data[c][: len(v)]
            m = np.isfinite(o)
            q = (a - o)[m] / e[m]
            s2, n = s2 + (q.real ** 2 + q.imag ** 2).sum(), n + 2 * m.sum()
    return np.sqrt(s2 / n)


def check():
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "mt_responses.zip")
        write_edis(p, cd.mt()[0])
        _, f, a, va = s.read_edis(p)
        _, f0, b, vb = s.read_edis(cd.MT_ARCHIVE)
        sel = np.sort(cd.rows_of(f0))
        rz = max(abs(a[c] - b[c][sel]).max() / abs(b[c][sel]).max() for c in a)
        rv = max(abs(va[c] - vb[c][sel]).max() for c in va)
        print(f"edi: frequencies {np.array_equal(f, f0[sel])}, max |d - d0| / max |d0| {rz:.1e}, max |var - var0| {rv:.1e}")
        p = os.path.join(tmp, "csem_responses.zip")
        write_emdata(p, cd.csem(mask=False)[0])
        _, _, a = s.read_emdata(p)
        _, _, b = s.read_emdata(cd.CSEM_ARCHIVE)
        k = cd.rows_of(s.read_emdata(p)[0])
        n = int(re.search(r"# Data:\s*(\d+)", next(s.member(p, ".emdata"))[1]).group(1))
        print(f"emdata: {n} rows, {2 * sum(np.isfinite(b[c][0][:, k]).sum() for c in b)} at the inverted frequencies")
        for c in a:
            m = np.isfinite(a[c][0])
            r = abs(a[c][0][m] - b[c][0][m]) / abs(b[c][0][m])
            print(f"emdata {c}: {m.sum()} of {np.isfinite(b[c][0][:, k]).sum()} data, "
                  f"max |d - d0| / |d0| {r.max():.1e}, errors equal {np.array_equal(a[c][1][m], b[c][1][m])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-date", default=datetime.date.today().strftime("%d_%m_%Y"))
    ap.add_argument("-check", action="store_true")
    a = ap.parse_args()
    if a.check:
        check()
        return
    os.makedirs(DEST, exist_ok=True)
    for name, run in MODELS.items():
        pts, tets, rho = merge(last_snapshot(run))
        base = os.path.join(DEST, f"{a.date}_{name}")
        meshio.write(base + ".vtu", meshio.Mesh(pts, [("tetra", tets)], cell_data={"rho": [rho]}), binary=True)
        np.savetxt(base + ".xyz", grid(pts, tets, rho), fmt="%.1f %.1f %.1f %.4e", header="x(m) y(m) z(m) rho(ohm-m)")
        kind = "mt" if run.removeprefix("box_").startswith("mt") else "csem"
        rms = write_responses(base + "_responses.zip", kind, predicted(run))
        print(f"{base}: {len(tets)} cells, RMS of the responses {rms:.3f}")


if __name__ == "__main__":
    main()
