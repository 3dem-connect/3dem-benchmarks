"""Depth slices and sections of a result: python plot.py <name>."""
import ast
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm

import secret_model as sm


def figure(grid, res, true=None, vmin=5, vmax=1000):
    """Depth slices of the model (and the true one), and sections."""
    rows = [("Inversion", res)] + ([] if true is None else [("True", true)])
    opts = {"norm": LogNorm(vmin, vmax), "cmap": "Spectral_r"}
    x, y, z = (n/1e3 for n in (grid.nodes_x, grid.nodes_y, grid.nodes_z))
    wires = np.array(sm.read_wires())/1e3

    depths = [40, 125, 250, 400, 600, 850]
    n = len(rows)
    fig, axs = plt.subplots(n + 1, 6, figsize=(17, 3*n + 3.2), squeeze=False,
                            constrained_layout=True)
    for (label, r), ax in zip(rows, axs):
        for d, a in zip(depths, ax):
            k = np.searchsorted(grid.nodes_z, -d) - 1
            im = a.pcolormesh(x, y, r[:, :, k].T, **opts)
            a.set_title(f"{label}, {-grid.nodes_z[k+1]:.0f}-"
                        f"{-grid.nodes_z[k]:.0f} m", fontsize=9)
            for w in wires:
                a.plot(w[:2], w[2:], "k-", lw=0.8)
            a.set(xlim=(-2.4, 2.4), ylim=(-2.4, 2.4), aspect="equal")
    for a, p in zip(axs[-1], [-1000, 0, 1000]*2):
        first = a in axs[-1][:3]
        nodes = grid.nodes_y if first else grid.nodes_x
        i = np.searchsorted(nodes, p + 1) - 1
        a.pcolormesh(x if first else y, z,
                     (res[:, i] if first else res[i]).T, **opts)
        a.set(xlim=(-2.4, 2.4), ylim=(-1.5, 0),
              title=f"{'y' if first else 'x'} = {p/1e3:g} km",
              xlabel=f"{'x' if first else 'y'} (km)")
    axs[0, 0].set_ylabel("y (km)")
    axs[-1, 0].set_ylabel("Depth (km)")
    fig.colorbar(im, ax=axs, label="Resistivity (Ωm)", shrink=0.7)
    return fig


def main(name):
    f = np.load(sm.OUT/f"{name}.npz")
    args = ast.literal_eval(str(f["args"]))
    fig = figure(sm.model_grid(args["width"]), f["res"],
                 f["true"] if args["synthetic"] else None)
    fig.savefig(sm.OUT/f"{name}.png", dpi=90)


if __name__ == "__main__":
    main(sys.argv[1])
