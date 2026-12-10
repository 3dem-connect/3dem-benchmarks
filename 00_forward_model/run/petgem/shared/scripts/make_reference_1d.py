#!/usr/bin/env python3
# --------------------------------------------------------------------------
# make_reference_1d.py - 1D references of the layered benchmark model
# (air / 500 ohm-m to 300 m / 5000 ohm-m), without the plate and cylinder.
#
#   fm_csem/reference/csem_1d.h5    empymod, Tx01 grounded wire and Tx02 loop
#                                   (4 sides), 1 A, f = 1 ... 1e4 Hz
#   fm_tdcsem/reference/tem_1d.h5   empymod, step-on of Tx01 / Tx02, E and
#                                   dB/dt at the 41 benchmark times, every 10th Rx01 receiver
#   fm_mt/reference/mt_1d.h5        analytic 2-layer impedance, Zxy = -Zyx = Ex/Hy (z up, exp(+i w t))
#
# All references are in the benchmark convention (the convention of the
# custemx results): x, y, z up, exp(+i w t), Z = E/H. From empymod (z down):
# Ex, Ey, Hz unchanged; Ez, Hx, Hy change sign. dB/dt of the step-on is mu0
# times the impulse response of H (within 0.2 % of the central difference of
# the step-on H at the benchmark times). Each wire side is integrated with
# SRCPTS_FD / SRCPTS_TD Gauss-Legendre points (median change against 201
# points below 1e-6, at most 1 % at 50 m from a wire with 101 points).
#
# Layout (h5py):
#   csem_1d.h5  frequencies (Nf,), receivers (Nr, 3),
#               Tx01, Tx02: data (Nf, Nr, 6) complex  Ex Ey Ez Hx Hy Hz
#   tem_1d.h5   times (Nt,), receivers (Nr, 3), receiver_index (Nr,) rows of
#               survey/receivers.txt, Tx01, Tx02: data (Nt, Nr, 6)  Ex Ey Ez dBx dBy dBz
#   mt_1d.h5    frequencies (Nf,), Zxy (Nf,) complex
#
# Usage (from 00_forward_model/run/petgem; needs empymod, h5py):
#   python3 shared/scripts/make_reference_1d.py [-np N] [csem] [tem] [mt]
# --------------------------------------------------------------------------
import argparse
import os
from multiprocessing import Pool

import h5py
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.normpath(os.path.join(HERE, "..", ".."))
MU0 = 4.0e-7 * np.pi

DEPTH = [0.0, 300.0]                 # empymod: interfaces, z down
RES = [1.0e8, 500.0, 5000.0]
SRC_DEPTH = 1.0e-3                   # wires just below z = 0
WIRE = [[0.0, 0.0, -500.0, 500.0]]   # x0 x1 y0 y1, current from 0 to 1
LOOP = [[-500.0, 500.0, -500.0, -500.0], [500.0, 500.0, -500.0, 500.0],
        [500.0, -500.0, 500.0, 500.0], [-500.0, -500.0, 500.0, -500.0]]
SRCPTS_FD = 101
SRCPTS_TD = 51
TD_RECEIVERS = slice(0, 151, 10)
# empymod receiver azimuth, dip and benchmark sign of the x, y, z components
AZIMUTH = np.array([0.0, 90.0, 0.0])
DIP = np.array([0.0, 0.0, 90.0])
SIGN = {False: np.array([1.0, 1.0, -1.0]), True: np.array([-1.0, -1.0, 1.0])}


def receivers():
    return np.loadtxt(os.path.join(PKG, "fm_csem", "survey", "receivers.txt"), comments="#")


def frequencies():
    return np.loadtxt(os.path.join(PKG, "fm_csem", "survey", "frequencies.txt"), comments="#")


def side_response(task):
    """x, y, z components of one wire side: (Nft, Nr, 3), benchmark sign applied."""
    import empymod
    (x0, x1, y0, y1), rx, freqtime, mrec, signal, srcpts = task
    n = rx.shape[0]
    rec = [np.tile(rx[:, 0], 3), np.tile(rx[:, 1], 3), np.tile(-rx[:, 2], 3),
           np.repeat(AZIMUTH, n), np.repeat(DIP, n)]
    out = empymod.bipole([x0, x1, y0, y1, SRC_DEPTH, SRC_DEPTH], rec, DEPTH, RES, freqtime, signal=signal,
                         mrec=mrec, srcpts=srcpts, strength=1.0, verb=1)
    out = np.asarray(out).reshape(np.size(freqtime), 3, n).transpose(0, 2, 1)
    return SIGN[mrec] * out


def responses(pool, rx, freqtime, signal, srcpts):
    """{tx: (Nft, Nr, 6)}: E and H of the grounded wire and the loop."""
    tasks = [(side, rx, freqtime, mrec, signal, srcpts) for sides in (WIRE, LOOP) for side in sides
             for mrec in (False, True)]
    parts = pool.map(side_response, tasks)
    out, k = {}, 0
    for tx, sides in ((1, WIRE), (2, LOOP)):
        e = h = 0.0
        for _ in sides:
            e, h, k = e + parts[k], h + parts[k + 1], k + 2
        out[tx] = np.concatenate([e, h], axis=-1)
    return out


def make_csem(pool, rx):
    f = frequencies()
    r = responses(pool, rx, f, None, SRCPTS_FD)
    path = os.path.join(PKG, "fm_csem", "reference", "csem_1d.h5")
    with h5py.File(path, "w") as h:
        h["frequencies"], h["receivers"] = f, rx
        for tx in (1, 2):
            h[f"Tx{tx:02d}/data"] = r[tx]
    print(f"wrote {path}")


def make_tem(pool, rx):
    t = np.loadtxt(os.path.join(PKG, "fm_tdcsem", "survey", "times.txt"), comments="#")
    idx = np.arange(rx.shape[0])[TD_RECEIVERS]
    e = responses(pool, rx[idx], t, 1, SRCPTS_TD)
    b = responses(pool, rx[idx], t, 0, SRCPTS_TD)
    path = os.path.join(PKG, "fm_tdcsem", "reference", "tem_1d.h5")
    with h5py.File(path, "w") as h:
        h["times"], h["receivers"], h["receiver_index"] = t, rx[idx], idx
        for tx in (1, 2):
            h[f"Tx{tx:02d}/data"] = np.concatenate([e[tx][..., :3], MU0 * b[tx][..., 3:]], axis=-1)
    print(f"wrote {path}")


def zxy_layered(f, rho=(500.0, 5000.0), thick=(300.0,)):
    """Surface impedance Ex/Hy of a layered half-space, exp(+i w t)."""
    w = 2 * np.pi * np.asarray(f, dtype=float)
    z = np.sqrt(1j * w * MU0 * rho[-1])
    for r, d in zip(rho[-2::-1], thick[::-1]):
        z0 = np.sqrt(1j * w * MU0 * r)
        g = np.sqrt(1j * w * MU0 / r)
        t = np.tanh(g * d)
        z = z0 * (z + z0 * t) / (z0 + z * t)
    return z


def make_mt():
    f = frequencies()
    path = os.path.join(PKG, "fm_mt", "reference", "mt_1d.h5")
    with h5py.File(path, "w") as h:
        h["frequencies"], h["Zxy"] = f, -zxy_layered(f)
    print(f"wrote {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kinds", nargs="*", default=["csem", "tem", "mt"])
    parser.add_argument("-np", type=int, default=4, help="worker processes")
    args = parser.parse_args()
    rx = receivers()
    if "mt" in args.kinds:
        make_mt()
    with Pool(args.np) as pool:
        if "csem" in args.kinds:
            make_csem(pool, rx)
        if "tem" in args.kinds:
            make_tem(pool, rx)


if __name__ == "__main__":
    main()
