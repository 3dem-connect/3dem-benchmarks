#!/usr/bin/env python3
"""
CSEM responses of the 100 Ohm-m half-space (empymod), PETGEM frame, 1 A.

    python3 scripts/make_reference.py

Output: reference/csem_halfspace.h5, [frequency x transmitter, station]
"""
import os

import empymod
import h5py
import numpy as np

import secret as s

DEPTH = 1.0
_, rx, _ = s.read_emdata("csem/csem_noisy_v1.zip")
x, y = rx[:, 0] - s.E0, rx[:, 1] - s.N0
z = np.full(x.size, DEPTH)
wires = [(w[0, 0], w[-1, 0], w[0, 1], w[-1, 1], DEPTH, DEPTH) for w in s.read_wires()]
parts = {"Ex": (False, 0, 0, 1), "Ey": (False, 90, 0, 1), "Hx": (True, 0, 0, -1), "Hy": (True, 90, 0, -1), "Hz": (True, 0, 90, 1)}

os.makedirs(os.path.join(s.CASE, "reference"), exist_ok=True)
with h5py.File(os.path.join(s.CASE, "reference", "csem_halfspace.h5"), "w") as h:
    for c, (mrec, az, dip, sign) in parts.items():
        h[c] = np.array([sign * np.asarray(empymod.bipole(w, (x, y, z, az, dip), [0], [2e14, 100.0], f, srcpts=101,
                                                          mrec=mrec, strength=1, verb=0)).conj()
                         for f in s.FREQUENCIES for w in wires]).astype(np.complex128)
