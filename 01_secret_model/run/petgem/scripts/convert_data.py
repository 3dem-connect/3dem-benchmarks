#!/usr/bin/env python3
"""
Convert the AMT and CSEM data to the PETGEM frame (x east, y north, z up,
exp(-i w t), E/H in SI).

    python3 scripts/convert_data.py

Output:
    outputs/observed_mt.h5     Z (Ohm), tipper and errors, [frequency, station]
    outputs/observed_csem.h5   E (V/m), H (A/m) for 1 A and errors,
                               [frequency x transmitter, station]
"""
import os

import h5py
import numpy as np

import secret as s

MIN_OFFSET = 300.0   # CSEM: distance to the wire (m)
MIN_SNR = 3.0        # CSEM: |d| / error
MT_ARCHIVE, CSEM_ARCHIVE = "amt/noisy_v1.zip", "csem/csem_noisy_v1.zip"
# PETGEM component: (edi component, factor from file units)
MT_PAIRS = {"Zxx": ("ZYY", 4e-4 * np.pi), "Zxy": ("ZYX", 4e-4 * np.pi), "Zyx": ("ZXY", 4e-4 * np.pi),
            "Zyy": ("ZXX", 4e-4 * np.pi), "Tzx": ("TY", -1.0), "Tzy": ("TX", -1.0)}
# emdata component: factor from file units to E (V/m) or H (A/m)
CSEM_SCALE = {"Ex": 1.0, "Ey": 1.0, "Bx": 1 / s.MU0, "By": 1 / s.MU0, "Bz": -1 / s.MU0}


def rows_of(freqs):
    return [int(np.argmin(abs(freqs - f))) for f in s.FREQUENCIES]


def write(path, data, errors, freqs):
    with h5py.File(path, "w") as h:
        h["frequencies"] = np.asarray(freqs, dtype=float)
        for c in data:
            h[c] = data[c].astype(np.complex128)
            h[c + "_error"] = errors[c]
    n = sum(np.isfinite(v).sum() for v in data.values())
    print(f"{os.path.relpath(path, s.CASE)}: {', '.join(data)}; {n} data")


def mt(archive=MT_ARCHIVE):
    _, f, d, v = s.read_edis(archive)
    k = rows_of(f)
    data = {c: w * d[q][k].conj() for c, (q, w) in MT_PAIRS.items()}
    err = {c: abs(w) * np.sqrt(v[q][k]) for c, (q, w) in MT_PAIRS.items()}
    return data, err, f[k]


def csem(archive=CSEM_ARCHIVE, mask=True):
    f, rx, d = s.read_emdata(archive)
    xy = rx[:, :2] - [s.E0, s.N0]
    near = np.array([[np.hypot(*(p - w[:, :2]).T).min() < MIN_OFFSET for p in xy] for w in s.read_wires()])
    k = rows_of(f)
    data, err = {}, {}
    for c, (v, e) in d.items():
        a, b = s.WIRE_LENGTH * CSEM_SCALE[c] * v[:, k].conj(), s.WIRE_LENGTH * abs(CSEM_SCALE[c]) * e[:, k]
        if mask:
            a[near[:, None, :] | (abs(a) < MIN_SNR * b)] = np.nan
        name = c.replace("B", "H")
        data[name] = a.transpose(1, 0, 2).reshape(-1, len(rx))
        err[name] = b.transpose(1, 0, 2).reshape(-1, len(rx))
    return data, err, np.repeat(f[k], len(near))


def main():
    os.makedirs(s.OUT, exist_ok=True)
    write(os.path.join(s.OUT, "observed_mt.h5"), *mt())
    data, err, f = csem()
    write(os.path.join(s.OUT, "observed_csem.h5"), data, err, f)
    for c, v in data.items():
        print(f"  {c}: {100 * np.isfinite(v).mean():.0f} % of the data kept")


if __name__ == "__main__":
    main()
