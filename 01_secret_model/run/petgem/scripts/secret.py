"""Secret model: readers of the AMT, CSEM and topography data."""
import io
import os
import re
import zipfile

import numpy as np

CASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA = os.path.abspath(os.path.join(CASE, "..", "..", "data"))
OUT = os.path.join(CASE, "outputs")

E0, N0 = 500000.0, 331593.1795450   # survey origin, UTM 31N (m)
Z0 = 600.0                          # elevation of z = 0 (m)
MU0 = 4e-7 * np.pi
WIRE_LENGTH = 3000.0                # normalization of the CSEM data (m)
FREQUENCIES = [1.0, 4.0, 16.0, 64.0, 256.0, 1024.0]
CSEM_TYPES = {"Ex": (1, 2), "Ey": (3, 4), "Bx": (11, 12), "By": (13, 14), "Bz": (15, 16)}


def member(archive, suffix):
    with zipfile.ZipFile(os.path.join(DATA, archive)) as z:
        for name in sorted(z.namelist()):
            if name.endswith(suffix) and not name.startswith("__MACOSX"):
                yield name, z.read(name).decode()


def read_emdata(archive):
    """frequencies, receivers [E, N, elevation] and {component: (d, error)} [tx, freq, rx], file units."""
    lines = next(member(archive, ".emdata"))[1].splitlines()

    def block(title, skip):
        i = next(k for k, line in enumerate(lines) if line.startswith(title))
        n = int(lines[i].split()[-1])
        return [line.split() for line in lines[i + skip:i + skip + n]]

    freqs = np.array([float(r[0]) for r in block("# CSEM Frequencies", 1)])
    rx = np.array([[float(v) for v in r[:3]] for r in block("# CSEM Receivers", 2)])
    ntx = len(block("# Transmitters", 2))
    d = np.array(block("# Data", 2), dtype=float)
    out = {}
    for name, (re_, im_) in CSEM_TYPES.items():
        v = np.full((ntx, freqs.size, len(rx)), np.nan + 0j)
        e = np.full(v.shape, np.nan)
        a, b = d[d[:, 0] == re_], d[d[:, 0] == im_]
        ia, ib = (tuple((q[:, k] - 1).astype(int) for k in (2, 1, 3)) for q in (a, b))
        v[ia], e[ia] = a[:, 4], a[:, 5]
        v[ib] += 1j * b[:, 4]
        out[name] = (v, e)
    return freqs, rx, out


def read_edis(archive):
    """names, frequencies, {component: [freq, site]} and {component: variance}, file units."""
    edis = sorted(member(archive, ".edi"), key=lambda t: int(re.search(r"RX(\d+)", t[0]).group(1)))
    names, data, var, freqs = [], {}, {}, None
    for k, (name, text) in enumerate(edis):
        b = {m.group(1): np.array(m.group(2).split(), dtype=float)
             for m in re.finditer(r">([A-Z.]+)\b[^\n]*//\s*\d+\s*\n([^>]*)", text)}
        freqs = b["FREQ"] if freqs is None else freqs
        assert np.allclose(b["FREQ"], freqs)
        names.append(os.path.basename(name))
        for c in ("ZXX", "ZXY", "ZYX", "ZYY", "TX", "TY"):
            x = ".EXP" if c[0] == "T" else ""
            data.setdefault(c, np.empty((freqs.size, len(edis)), complex))[:, k] = b[c + "R" + x] + 1j * b[c + "I" + x]
            var.setdefault(c, np.empty((freqs.size, len(edis))))[:, k] = b[c + ("VAR.EXP" if x else ".VAR")]
    return names, freqs, data, var


def read_wires():
    """Transmitter polylines, local x, y and elevation (m)."""
    return [np.loadtxt(io.StringIO(text)) for _, text in member("csem/tx.zip", ".dat")]


class Dem:
    """Bilinear elevation at local x, y (m)."""

    def __init__(self):
        text = next(member("topo.zip", ".asc"))[1].splitlines()
        h = {line.split()[0]: float(line.split()[1]) for line in text[:6]}
        self.x0, self.y0, self.c = h["xllcorner"], h["yllcorner"], h["cellsize"]
        self.z = np.loadtxt(text[6:])[::-1]

    def __call__(self, x, y):
        u = (np.asarray(x) + E0 - self.x0) / self.c
        v = (np.asarray(y) + N0 - self.y0) / self.c
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b, z = u - i, v - j, self.z
        return (1 - b) * ((1 - a) * z[j, i] + a * z[j, i + 1]) + b * ((1 - a) * z[j + 1, i] + a * z[j + 1, i + 1])
