"""Shared helpers of the PETGEM runs of the 3D-EM forward benchmark.

Readers of the fm.csem, fm.mt and fm.tdcsem responses in the benchmark
convention, receiver patches, the receiver mask near the wires and the
misfit statistics used by the postprocess scripts of each case.

Benchmark convention (custemx results): x, y, z up, exp(+i w t), H in A/m,
dB/dt in T/s. PETGEM writes frequency-domain results for exp(-i w t) in the
same frame, so they are conjugated (FD_TO_BENCHMARK); time-domain results are
real and taken as they are.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.normpath(os.path.join(HERE, "..", ".."))
FORWARD = os.path.normpath(os.path.join(PKG, "..", ".."))
REPO = os.path.normpath(os.path.join(FORWARD, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "utils"))
sys.path.insert(0, os.path.join(FORWARD, "utils"))

FREQUENCIES = [1.0, 10.0, 100.0, 1000.0, 10000.0]
CSEM_COMPONENTS = ("Ex", "Ey", "Ez", "Hx", "Hy", "Hz")
TEM_COMPONENTS = ("Ex", "Ey", "Ez", "dBx", "dBy", "dBz")
TEM_PETGEM = ("Ex", "Ey", "Ez", "dBxdt", "dBydt", "dBzdt")
MT_COMPONENTS = ("Zxx", "Zxy", "Zyx", "Zyy", "Tx", "Ty")
MT_PETGEM = ("Zxx", "Zxy", "Zyx", "Zyy", "Tzx", "Tzy")
PATCHES = {1: slice(0, 151), 2: slice(151, 700)}
TRANSMITTERS = (1, 2)
WIRE_DISTANCE = 50.0


def fd_to_benchmark(a):
    """Frequency-domain PETGEM value (exp(-i w t)) in the benchmark convention."""
    return np.conj(a)


def receivers(case="fm_csem"):
    return np.loadtxt(os.path.join(PKG, case, "survey", "receivers.txt"), comments="#")


def wire_distance(rx):
    """Horizontal distance (m) of each receiver to the grounded wire and the loop."""
    x, y = rx[:, 0], rx[:, 1]
    d_wire = np.hypot(x, np.clip(np.abs(y) - 500.0, 0.0, None))
    dx = np.abs(np.abs(x) - 500.0)
    dy = np.abs(np.abs(y) - 500.0)
    d_side_x = np.where(np.abs(y) <= 500.0, dx, np.hypot(dx, np.abs(y) - 500.0))
    d_side_y = np.where(np.abs(x) <= 500.0, dy, np.hypot(dy, np.abs(x) - 500.0))
    return np.minimum(d_wire, np.minimum(d_side_x, d_side_y))


def far_mask(rx, distance=WIRE_DISTANCE):
    return wire_distance(rx) >= distance


def read_csem(path):
    """fm.csem responses: {tx: (Nr, 6) complex}, benchmark convention."""
    import functions as petgem
    r = petgem.readAllResponses(path)
    return {k: fd_to_benchmark(np.stack([np.ravel(r["sources"][k][c]) for c in CSEM_COMPONENTS], axis=-1))
            for k in r["sources"]}


def read_mt(path):
    """fm.mt responses: (Nr, 6) complex Zxx Zxy Zyx Zyy Tx Ty, benchmark convention."""
    import functions as petgem
    r = petgem.readMtResponses(path)
    return fd_to_benchmark(np.stack([np.ravel(r[c]) for c in MT_PETGEM], axis=-1))


def read_tem(path, times):
    """fm.tdcsem responses at `times`: {tx: (Nt, Nr, 6)}, linear in log t."""
    import functions as petgem
    import h5py
    with h5py.File(path, "r") as f:
        ntx = int(np.asarray(f.attrs["num_sources"]).ravel()[0])
    out = {}
    for k in range(1, ntx + 1):
        r = petgem.readTdResponses(path, source=k)
        t = np.asarray(r["times"])
        keep = t > 0.0
        lt = np.log(t[keep])
        comps = []
        for c in TEM_PETGEM:
            a = np.real(np.asarray(r[c]))[:, keep]
            comps.append(np.stack([np.interp(np.log(times), lt, row) for row in a], axis=-1))
        out[k] = np.stack(comps, axis=-1)
    return out


def relative_error(a, b):
    """|a - b| / |b| elementwise (b = reference)."""
    return np.abs(a - b) / np.abs(b)


def misfit(a, b, mask=None, floor=None, scale=None):
    """Median and 90th percentile of |a - b| / |b| (%) over the receivers of mask.

    floor drops the reference values below floor * scale; scale defaults to
    max |b| over the receivers of mask.
    """
    a, b = np.asarray(a), np.asarray(b)
    sel = np.ones(b.shape, dtype=bool) if mask is None else np.broadcast_to(mask, b.shape).copy()
    if floor is not None and sel.any():
        sel &= np.abs(b) >= floor * (np.max(np.abs(b[sel])) if scale is None else scale)
    if not sel.any():
        return {"median": float("nan"), "p90": float("nan"), "n": 0}
    e = 100.0 * relative_error(a[sel], b[sel])
    return {"median": float(np.median(e)), "p90": float(np.percentile(e, 90)), "n": int(sel.sum())}


def field_scale(b, mask, c):
    """max |b| over the receivers of mask and the three components of the field (E or H) of component c."""
    b = np.asarray(b)
    k = 3 * (c // 3)
    return float(np.max(np.abs(b[..., mask, k:k + 3]))) if b.ndim == 3 else float(np.max(np.abs(b[mask, k:k + 3])))


def custemx_file(kind, tag, rx_patch, tx=None):
    name = f"21_11_2026_{tag}_Rx{rx_patch:02d}" + (f"_Tx{tx:02d}" if tx else "") + ".dat"
    return os.path.join(FORWARD, f"{kind}_results", "custemx", name)


def write_validation(path, report):
    with open(path, "w") as f:
        json.dump(report, f, indent=1)


def read_validation(path):
    with open(path) as f:
        return json.load(f)


def print_table(rows, header):
    widths = [max(len(str(r[i])) for r in rows + [header]) for i in range(len(header))]
    line = "  ".join(f"{h:>{w}}" for h, w in zip(header, widths))
    out = [line, "-" * len(line)]
    out += ["  ".join(f"{str(v):>{w}}" for v, w in zip(r, widths)) for r in rows]
    return "\n".join(out)
