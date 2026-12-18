#!/usr/bin/env python3
"""
MT and CSEM inversions: data fit and recovered resistivity.

    python3 scripts/analyze_inversion.py [> outputs/inversion.txt]

Tables: RMS per frequency and component; log10(rho) by depth below the ground
in the survey area (|x|, |y| <= 2 km), both models.
Figure: outputs/inversion_slices.png, depth slices of both models.
"""
import os
import sys

import h5py
import numpy as np
from scipy.spatial import cKDTree

import secret as s
from analyze_pilot import CSEM, MT, load

sys.path.insert(0, os.path.join(s.CASE, "..", "..", "..", "..", "examples", "shared"))
from inversion_results import parse_vtu_model  # noqa: E402

RUNS = {"MT": ("mt", MT, "mt_topo_256hz", 1), "MT 200": ("mt", MT, "mt_topo_256hz_rho200", 1),
        "MT 200 box": ("mt", MT, "box_mt_topo_256hz_rho200", 1), "CSEM": ("csem", CSEM, "csem_topo", 4)}
DEPTHS = [25, 50, 100, 150, 200, 300, 400, 500, 600, 800, 1000, 1500]
SLICES = [50, 150, 300, 500, 800]


def ground(x, y):
    return s.Dem()(x, y) - s.Z0


def fit(kind, names, run, ntx):
    out = os.path.join(s.OUT, "inv_" + run)
    pre = load(os.path.join(out, "responses.h5"), names, "predicted_")
    bundle = os.path.join(s.OUT, f"input_{run.removeprefix('box_')}.h5")
    with h5py.File(bundle) as h:
        obs = {c: np.asarray(h["observed/" + c]) for c in names}
        err = {c: np.asarray(h[f"observed/{c}_error"]) for c in names}
    z = np.sqrt(abs(obs["Zxy"] * obs["Zyx"])) if kind == "mt" else None
    nf = len(obs[names[0]]) // ntx
    r = {}
    for c in names:
        e = err[c]
        e = np.maximum(e, 0.01 * abs(obs[c])) if kind == "csem" else np.maximum(e, 0.005 if c[0] == "T" else 0.02 * z)
        r[c] = ((obs[c] - pre[c]) / e).reshape(nf, ntx, -1)
    return r


def rms(v):
    v = np.concatenate([np.ravel(a) for a in v]) if isinstance(v, list) else np.ravel(v)
    v = v[np.isfinite(v)]
    return np.sqrt((abs(v) ** 2).mean() / 2)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    g = np.arange(-2000.0, 2001.0, 50.0)
    X, Y = np.meshgrid(g, g)
    zg = ground(X, Y)
    models = {}
    for label, (kind, names, run, ntx) in RUNS.items():
        r = fit(kind, names, run, ntx)
        print(f"\n{label}: RMS {rms(list(r.values())):.3f}\n{'f (Hz)':>8}" + "".join(f"{c:>7}" for c in names) + f"{'all':>7}")
        for k in range(len(r[names[0]])):
            print(f"{s.FREQUENCIES[k]:8g}" + "".join(f"{rms(r[c][k]):7.2f}" for c in names) + f"{rms([r[c][k] for c in names]):7.2f}")
        print(f"{'all':>8}" + "".join(f"{rms(r[c]):7.2f}" for c in names))
        if ntx > 1:
            print("per transmitter: " + " ".join(f"{rms([r[c][:, t] for c in names]):.2f}" for t in range(ntx)))
        site = np.array([rms([r[c][..., i] for c in names]) for i in range(r[names[0]].shape[-1])])
        a = np.concatenate([abs(np.ravel(v)) for v in r.values()])
        a = a[np.isfinite(a)] / np.sqrt(2)
        print(f"per station: median {np.median(site):.2f}, p95 {np.percentile(site, 95):.2f}, max {site.max():.2f}; data above 3 errors: {100 * (a > 3).mean():.2f} %")
        x, y, z, rho, _, _ = parse_vtu_model(os.path.join(s.OUT, "inv_" + run))
        earth = rho < 1e7
        models[label] = cKDTree(np.column_stack([x, y, z])[earth]), np.log10(rho[earth])

    def sample(label, d):
        tree, v = models[label]
        return v[tree.query(np.column_stack([X.ravel(), Y.ravel(), (zg - d).ravel()]))[1]].reshape(X.shape)

    print(f"\n{'depth':>6} " + " ".join(f"{k + ' p5/50/95':>16}" for k in models) + "  corr/rms: MT-CSEM, MT200-CSEM, box-CSEM, box-MT200")
    for d in DEPTHS:
        v = {k: sample(k, d) for k in models}
        t = ["/".join(f"{10 ** q:.0f}" for q in np.percentile(v[k], [5, 50, 95])) for k in models]
        c = [(a, b) for a, b in (("MT", "CSEM"), ("MT 200", "CSEM"), ("MT 200 box", "CSEM"), ("MT 200 box", "MT 200"))]
        print(f"{d:6d} " + " ".join(f"{q:>16}" for q in t) + "".join(
            f" {np.corrcoef(v[a].ravel(), v[b].ravel())[0, 1]:5.2f}/{np.sqrt(((v[a] - v[b]) ** 2).mean()):4.2f}" for a, b in c))

    wires = s.read_wires()
    fig, ax = plt.subplots(len(models), len(SLICES), figsize=(17, 11), sharex=True, sharey=True, constrained_layout=True)
    for i, label in enumerate(models):
        for j, d in enumerate(SLICES):
            im = ax[i, j].pcolormesh(X / 1e3, Y / 1e3, sample(label, d), cmap="Spectral", vmin=0.7, vmax=3.3, shading="nearest", rasterized=True)
            for w in wires:
                ax[i, j].plot(w[:, 0] / 1e3, w[:, 1] / 1e3, "k-", lw=0.7)
            ax[i, j].set(aspect="equal", xlim=(-2, 2), ylim=(-2, 2))
            if i == 0:
                ax[i, j].set_title(f"{d} m")
        ax[i, 0].set_ylabel(f"{label}\ny (km)")
    for q in ax[-1]:
        q.set_xlabel("x (km)")
    cb = fig.colorbar(im, ax=ax, ticks=[1, 1.5, 2, 2.5, 3], shrink=0.8)
    cb.set_ticklabels(["10", "32", "100", "316", "1000"])
    cb.set_label("resistivity (ohm-m)")
    fig.savefig(os.path.join(s.OUT, "inversion_slices.png"), dpi=110)


if __name__ == "__main__":
    main()
