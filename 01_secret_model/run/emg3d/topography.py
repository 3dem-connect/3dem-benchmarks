"""Effect of the topography: the final model of a run, draped or flat.

    python topography.py <name> <frequency>

Each column of the computational mesh gets the DEM elevation, rounded to the
12.5 m cells; sources and receivers follow this discretized surface.
"""
import sys
import zipfile

import emg3d
import numpy as np
from scipy.interpolate import RegularGridInterpolator

import secret_model as sm

DZ = 12.5


def read_dem():
    """Interpolator of the elevation at survey x, y (m); constant outside."""
    with zipfile.ZipFile(sm.DATA.parent/"topo.zip") as z:
        name = next(n for n in z.namelist()
                    if n.endswith(".asc") and "__MACOSX" not in n)
        lines = z.read(name).decode().splitlines()
    h = {k: float(v) for k, v in (ln.split() for ln in lines[:6])}
    dem = np.loadtxt(lines[6:])[::-1]
    x = h["xllcorner"] - sm.E0 + h["cellsize"]*np.arange(dem.shape[1])
    y = h["yllcorner"] - sm.N0 + h["cellsize"]*np.arange(dem.shape[0])
    i, j = abs(x) < 4500, abs(y) < 4500
    dem = dem[np.ix_(j, i)].T
    assert dem.min() > 0
    f = RegularGridInterpolator((x[i], y[j]), dem)
    lim = x[i][[0, -1]], y[j][[0, -1]]
    return lambda x, y: f((np.clip(x, *lim[0]), np.clip(y, *lim[1])))


def simulate(freq, res_inv, grid_inv, topo, workers):
    """Responses with (topo=True) or without topography, and the survey."""
    survey = sm.create_survey([freq])
    g = sm.comp_grid(freq, dz=DZ)
    dem = read_dem()
    xx, yy = np.meshgrid(g.cell_centers_x, g.cell_centers_y, indexing="ij")
    line = np.linspace(-2000, 2000, 41)
    mean = dem(*np.meshgrid(line, line)).mean()
    surf = DZ*np.round((dem(xx, yy) - mean)/DZ)*topo

    # Resistivity from the inversion model, at the same depth
    depth = g.cell_centers_z - surf[:, :, None]
    def index(nodes, v):
        return np.clip(np.searchsorted(nodes, v) - 1, 0, nodes.size - 2)
    ix = index(grid_inv.nodes_x, xx)[:, :, None]
    iy = index(grid_inv.nodes_y, yy)[:, :, None]
    iz = index(grid_inv.nodes_z, np.minimum(depth, -1))
    res = np.where(depth > 0, sm.AIR, res_inv[ix, iy, iz])

    def height(x, y):  # Lowest surface of the columns around a point
        out = np.inf
        for dx in (-1, 1):
            for dy in (-1, 1):
                out = np.minimum(out, surf[index(g.nodes_x, x + dx),
                                           index(g.nodes_y, y + dy)])
        return out

    sources = {}
    for name, w in zip(survey.sources, sm.read_wires()):
        t = np.linspace(0, 1, 31)
        x, y = w[0] + t*(w[1] - w[0]), w[2] + t*(w[3] - w[2])
        sources[name] = emg3d.TxElectricWire(
            np.c_[x, y, height(x, y) - 0.1])
    receivers = {}
    for name, r in survey.receivers.items():
        x, y, _, az, el = r.coordinates
        receivers[name] = type(r)(
            (x, y, float(height(x, y)) - sm.DEPTH, az, el))

    sim = emg3d.Simulation(
        survey=emg3d.Survey(sources, receivers, survey.frequencies),
        model=emg3d.Model(g, res, mapping="Resistivity"), gridding="same",
        max_workers=workers, solver_opts={"tol": 1e-5}, tqdm_opts=False)
    sim.compute()
    return sim.data.synthetic.data[..., 0], survey, surf


def main(name, freq, workers=2):
    sm.persistent_pool(workers)
    guard = sm.MemoryGuard()
    f = np.load(sm.OUT/f"{name}.npz")
    grid = sm.model_grid()
    flat, survey, _ = simulate(freq, f["res"], grid, False, workers)
    topo, _, surf = simulate(freq, f["res"], grid, True, workers)
    obs = survey.data.observed.data[..., 0]
    std = survey.standard_deviation.data[..., 0]
    comp = sm.components(survey)
    print(f"{freq:g} Hz, surface {surf.min():.0f} to {surf.max():.0f} m, "
          f"peak {guard.peak:.1f} GB")
    for c in sm.COMPONENTS:
        i = comp == c
        def rms(a):
            return np.sqrt(np.nanmean(abs(a[:, i]/std[:, i])**2)/2)
        d = abs(topo - flat)[:, i]/std[:, i]
        d = d[np.isfinite(obs[:, i])]
        rel = (abs(topo - flat)/abs(obs))[:, i]
        print(f"  {c}: |topo-flat|/std median {np.median(d):.2f} p90 "
              f"{np.percentile(d, 90):.2f}, relative {100*np.nanmedian(rel):.0f}"
              f" %; rms flat {rms(flat-obs):.2f}, topo {rms(topo-obs):.2f}")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))
