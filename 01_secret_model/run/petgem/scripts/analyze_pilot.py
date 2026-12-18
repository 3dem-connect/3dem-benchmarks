#!/usr/bin/env python3
"""
Pilot: responses of the 100 Ohm-m half-space at p2, flat and topography meshes.

    python3 scripts/analyze_pilot.py [> outputs/pilot.txt]

Tables (values in data errors): median and 95th percentile of |difference|,
real and imaginary parts.
    flat - 1D      mesh error
    topo - flat    topography signal
    obs - topo     data misfit of the starting model
Scale: real factor between observed and predicted data.
"""
import os
import re

import h5py
import numpy as np

import secret as s

MT = ["Zxx", "Zxy", "Zyx", "Zyy", "Tzx", "Tzy"]
CSEM = ["Ex", "Ey", "Hx", "Hy", "Hz"]


def load(path, names, prefix=""):
    with h5py.File(path) as h:
        out = {}
        for c in names:
            v = np.asarray(h[prefix + c])
            out[c] = v["r"] + 1j * v["i"] if v.dtype.names else v if np.iscomplexobj(v) else v[..., 0] + 1j * v[..., 1]
    return out


def errors(path, names):
    with h5py.File(path) as h:
        return {c: np.asarray(h[c + "_error"]) for c in names}


def analytic():
    w = 2 * np.pi * np.array(s.FREQUENCIES)
    z = np.sqrt(-1j * w * s.MU0 * 100.0)[:, None] * np.ones((1, 451))
    return {"Zxx": 0 * z, "Zxy": -z, "Zyx": z, "Zyy": 0 * z, "Tzx": 0 * z, "Tzy": 0 * z}


def stat(a, b, e):
    d = np.abs(np.r_[(a - b).real.ravel(), (a - b).imag.ravel()]) / np.r_[e.ravel(), e.ravel()]
    d = d[np.isfinite(d)]
    return f"{np.median(d):8.2f}/{np.percentile(d, 95):<8.2f}"


def main():
    for kind, names, ntx in (("mt", MT, 1), ("csem", CSEM, 4)):
        run = {m: os.path.join(s.OUT, f"pilot_{kind}_{m}") for m in ("flat", "topo")}
        missing = [p for p in run.values() if not os.path.exists(os.path.join(p, "responses.h5"))]
        if missing:
            print(f"{kind}: missing {', '.join(os.path.relpath(p, s.CASE) for p in missing)}")
            continue
        p = {m: load(os.path.join(d, "responses.h5"), names, "predicted_") for m, d in run.items()}
        obs_file = os.path.join(s.OUT, f"observed_{kind}.h5")
        obs, err = load(obs_file, names), errors(obs_file, names)
        ref = analytic() if kind == "mt" else load(os.path.join(s.CASE, "reference", "csem_halfspace.h5"), names)
        print(f"\n{kind.upper()}\n{'f (Hz)':>7} {'':>4} {'flat - 1D':>17} {'topo - flat':>17} {'obs - topo':>17} {'scale':>7}")
        for k, f in enumerate(s.FREQUENCIES):
            r = slice(k * ntx, (k + 1) * ntx)
            for c in names:
                o, t, fl, e = obs[c][r], p["topo"][c][r], p["flat"][c][r], err[c][r]
                e = np.where(np.isfinite(o), e, np.nan)
                g = np.isfinite(o)
                scale = (o[g] * t[g].conj() / e[g] ** 2).real.sum() / (abs(t[g]) ** 2 / e[g] ** 2).sum()
                txt = f"{scale:7.2f}" if c in ("Zxy", "Zyx") or kind == "csem" else ""
                print(f"{f:7g} {c:>4} {stat(fl, ref[c][r], e)} {stat(t, fl, e)} {stat(o, t, e)} {txt}")
        for m, d in run.items():
            log = open(os.path.join(d, "im.out")).read()
            rms = re.search(r"RMS of predicted data\s*=\s*(\S+)", log)
            solve = re.search(r"Linear solve\s*=\s*(\S+)", log)
            total = re.search(r"Total\s*=\s*(\S+)", log)
            print(f"{kind} {m}: RMS {rms and rms.group(1)}, linear solve {solve and solve.group(1)}, total {total and total.group(1)}")


if __name__ == "__main__":
    main()
