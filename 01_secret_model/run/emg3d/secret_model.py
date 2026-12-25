"""CSEM inversion of the 3D-EM Connect secret model with emg3d and SimPEG.

Frame: x east, y north, z up, in metres from the survey origin; the surface is
flat at z = 0, so z is the (negative) depth below the topography.
"""
import atexit
import os
import threading
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import emg3d
import inversion_ideas as ii
import numpy as np
import psutil
from emg3d import _multiprocessing as _mp
from scipy.constants import mu_0
from scipy.sparse import csr_array, eye_array
from scipy.sparse.linalg import LinearOperator

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data" / "csem"
OUT = HERE / "results"
E0, N0 = 500000.0, 331593.1795450  # Survey origin, UTM 31N
LENGTH = 3000.0  # The data are normalized by the wire length
AIR = 1e8
DEPTH = 1.0  # Sources (0.1 m) and receivers (1 m) are just below the surface

# Component: (emdata types of Re and Im, factor to V/m or A/m, azimuth, dip).
# The H of emg3d has the opposite sign of the (z-up) benchmark data. The Bz of
# the data is positive downwards, contrary to the README (east-north-up), so
# there the two signs cancel.
COMPONENTS = {
    "Ex": ((1, 2), LENGTH, 0, 0),
    "Ey": ((3, 4), LENGTH, 90, 0),
    "Bx": ((11, 12), -LENGTH/mu_0, 0, 0),
    "By": ((13, 14), -LENGTH/mu_0, 90, 0),
    "Bz": ((15, 16), LENGTH/mu_0, 0, 90),
}


# --- Data --------------------------------------------------------------------

def read_emdata(name="csem_noisy_v1.zip"):
    """Return frequencies, receiver x/y, {component: (data, error)}.

    Data and errors have the shape (source, receiver, frequency), in V/m or
    A/m with the signs of emg3d. The errors apply to Re and Im each.
    """
    with zipfile.ZipFile(DATA / name) as z:
        member = [n for n in z.namelist()
                  if n.endswith(".emdata") and "__MACOSX" not in n][0]
        lines = z.read(member).decode().splitlines()

    def block(title, skip):
        i = next(k for k, ln in enumerate(lines) if ln.startswith(title))
        n = int(lines[i].split()[-1])
        return [ln.split() for ln in lines[i+skip:i+skip+n]]

    freqs = np.array([float(r[0]) for r in block("# CSEM Frequencies", 1)])
    rec = np.array([r[:2] for r in block("# CSEM Receivers", 2)], dtype=float)
    d = np.array(block("# Data", 2), dtype=float)
    out = {}
    for comp, ((re, im), factor, _, _) in COMPONENTS.items():
        data = np.zeros((4, len(rec), freqs.size), dtype=complex)
        error = np.full(data.shape, np.nan)
        for typ, unit in ((re, 1), (im, 1j)):
            q = d[d[:, 0] == typ]
            i = tuple((q[:, k]-1).astype(int) for k in (2, 3, 1))
            data[i] += unit*factor*q[:, 4]
            error[i] = abs(factor)*q[:, 5]
        out[comp] = data, error
    return freqs, rec - [E0, N0], out


def read_wires():
    """Return the end points (x0, x1, y0, y1) of the four wires."""
    with zipfile.ZipFile(DATA / "tx.zip") as z:
        names = sorted(n for n in z.namelist()
                       if n.endswith(".dat") and "__MACOSX" not in n)
        wires = [np.array(z.read(n).decode().split(), float).reshape(-1, 3)
                 for n in names]
    return [(w[0, 0], w[-1, 0], w[0, 1], w[-1, 1]) for w in wires]


def wire_offset(xy, wire):
    """Distance of the points to a wire."""
    a, b = np.array(wire)[[0, 2]], np.array(wire)[[1, 3]]
    t = np.clip((xy - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(xy - a - t[:, None]*(b - a), axis=1)


def create_survey(frequencies, every=2, floor_e=0.10, floor_b=0.05,
                  min_offset=300.0, min_snr=3.0):
    """Survey with the masked, noisy data; `every` n-th station of a line."""
    freqs, xy, data = read_emdata()
    wires = read_wires()
    k = [int(np.argmin(abs(freqs - f))) for f in frequencies]
    station = np.round((xy[:, 1] + 2000)/100).astype(int)
    use = station % every == 0

    observed, std, receivers = [], [], {}
    near = np.array([wire_offset(xy, w) < min_offset for w in wires])
    for comp, (d, e) in data.items():
        d, e = d[:, use][:, :, k].copy(), e[:, use][:, :, k]
        d[near[:, use]] = np.nan + 1j*np.nan
        d[~(abs(d) >= min_snr*e)] = np.nan + 1j*np.nan
        floor = floor_e if comp[0] == "E" else floor_b
        observed.append(d)
        std.append(np.sqrt(e**2 + (floor*np.nan_to_num(abs(d)))**2))
        Rx = emg3d.RxElectricPoint if comp[0] == "E" else emg3d.RxMagneticPoint
        for i in np.flatnonzero(use):
            receivers[f"{comp}-{i+1:04d}"] = Rx(
                (*xy[i], -DEPTH, *COMPONENTS[comp][2:]))

    survey = emg3d.Survey(
        sources={f"Tx{i+1}": emg3d.TxElectricDipole((*w, -0.1, -0.1))
                 for i, w in enumerate(wires)},
        receivers=receivers,
        frequencies={f"f{freqs[i]:g}": freqs[i] for i in k},
        data=np.concatenate(observed, axis=1),
    )
    survey.standard_deviation = np.concatenate(std, axis=1)
    return survey


def components(survey):
    """Component name of each receiver."""
    return np.array([r.split("-")[0] for r in survey.receivers])


# --- Meshes and emg3d simulation ---------------------------------------------

def model_grid(width=200.0):
    """Inversion mesh; one air cell on top, two padding cells on the sides."""
    n = int(4800/width)
    h = np.r_[800, 400, np.full(n, width), 400, 800]
    hz = np.r_[25, 25, 50, 50, 50, 50, 75, 75, 100, 100, 100, 150, 150, 200,
               300, 500][::-1]
    return emg3d.TensorMesh(
        [h, h, np.r_[hz, 100.0]], origin=(-3600, -3600, -hz.sum()))


def comp_grid(frequency, width=100.0, dz=25.0):
    """Computational mesh; the surface is on a node."""
    return emg3d.construct_mesh(
        frequency=frequency, properties=[100, 100, 100, 1e4],
        center=(0, 0, 0), mapping="Resistivity",
        domain=([-2100, 2100], [-2100, 2100], [-1000, 50]),
        min_width_limits=([width]*2, [width]*2, [dz]*2),
        stretching=([1.0, 1.4], [1.0, 1.4], [1.05, 1.4]),
        center_on_edge=True, max_buffer=20000, lambda_from_center=True)


def create_simulation(survey, grid, res, workers, tol=1e-5):
    """emg3d simulation with one computational mesh per frequency."""
    grids = {name: comp_grid(f) for name, f in survey.frequencies.items()}
    return emg3d.Simulation(
        survey=survey, max_workers=workers,
        model=emg3d.Model(grid, np.log(res), mapping="LnResistivity"),
        gridding="dict", gridding_opts={s: grids for s in survey.sources},
        solver_opts={"tol": tol},
        tqdm_opts=False)


def start_model(grid, res):
    """Homogeneous subsurface below air."""
    z = np.broadcast_to(grid.cell_centers_z, grid.shape_cells)
    return np.where(z > 0, AIR, float(res))


# --- Resources ---------------------------------------------------------------

def _exit_with_parent():
    """Worker initializer: exit if the main process was killed."""
    parent = os.getppid()

    def watch():
        while os.getppid() == parent:
            time.sleep(2)
        os._exit(1)

    threading.Thread(target=watch, daemon=True).start()


def persistent_pool(workers):
    """Let emg3d reuse one worker pool instead of a new one for each call."""
    if workers < 2:
        return
    pool = ProcessPoolExecutor(workers, initializer=_exit_with_parent)
    atexit.register(pool.shutdown, cancel_futures=True)

    def process_map(fn, *iterables, max_workers, **kwargs):
        return list(pool.map(fn, *iterables))

    process_map.count = 0
    _mp.process_map = process_map


class MemoryGuard(threading.Thread):
    """Track the memory of this process and its workers; stop at the limit."""

    def __init__(self, limit=12.0, interval=2.0):
        super().__init__(daemon=True)
        self.limit, self.interval, self.peak = limit, interval, 0.0
        self.start()

    def run(self):
        me = psutil.Process()
        while True:
            total, children = me.memory_info().rss, me.children(recursive=True)
            for p in children:
                try:
                    total += p.memory_info().rss
                except psutil.Error:
                    pass
            self.peak = max(self.peak, total/1e9)
            if total/1e9 > self.limit:
                print(f"STOP: {total/1e9:.1f} GB > {self.limit} GB", flush=True)
                for p in children:
                    try:
                        p.kill()
                    except psutil.Error:
                        pass
                os._exit(3)
            time.sleep(self.interval)


# --- SimPEG ------------------------------------------------------------------

class Simulation(ii.base.Simulation):
    """emg3d in the inversion framework; from the emg3d gallery example.

    The adjoint fields need a tighter tolerance than `jvec` for the same
    accuracy (tested against 1e-5): 1e-2 in `jvec` gives errors of 1-3 %, 1e-4
    in `jtvec` about 1 %. The gradient, which is the first `jtvec` after a new
    model, uses 1e-5.
    """

    TOL_JVEC, TOL_JTVEC, TOL_GRADIENT = 1e-2, 1e-4, 1e-5

    def __init__(self, simulation, res):
        self.simulation = simulation
        self.shape = res.shape
        active = res.ravel("F") < AIR/10
        self.active = active
        self.P = csr_array(eye_array(active.size, format="csc")[:, active])
        self.fixed = np.where(active, 0, np.log(res.ravel("F")))
        self.finite = np.isfinite(simulation.data.observed.data)
        self.current = None
        self.calls = {"forward": 0, "jvec": 0, "jtvec": 0}

    @property
    def n_params(self):
        return self.P.shape[1]

    @property
    def n_data(self):
        return 2*int(self.finite.sum())

    def to_real(self, data):
        return np.r_[data[self.finite].real, data[self.finite].imag]

    def to_complex(self, vector):
        data = np.full(self.finite.shape, np.nan + 0j)
        real, imag = np.split(np.ravel(vector), 2)
        data[self.finite] = real + 1j*imag
        return data

    def log_res(self, model):
        return (self.fixed + self.P @ model).reshape(self.shape, order="F")

    def update(self, model):
        if self.current is None or not np.array_equal(model, self.current):
            self.simulation.clean("computed")
            self.simulation.model.property_x = self.log_res(model)
            _ = self.simulation.misfit
            self.current = model.copy()
            self.calls["forward"] += 1
            self.first = True

    def __call__(self, model):
        self.update(model)
        return self.to_real(self.simulation.data.synthetic.data)

    def jacobian(self, model):
        model = model.copy()

        def matvec(vector):
            self.update(model)
            self.calls["jvec"] += 1
            self.simulation.tol_gradient = self.TOL_JVEC
            cells = (self.P @ np.ravel(vector)).reshape(self.shape, order="F")
            return self.to_real(self.simulation.jvec(cells))

        def rmatvec(vector):
            self.update(model)
            self.calls["jtvec"] += 1
            self.simulation.tol_gradient = (
                self.TOL_GRADIENT if self.first else self.TOL_JTVEC)
            self.first = False
            cells = self.simulation.jtvec(self.to_complex(vector))
            return self.P.T @ cells.ravel("F")

        return LinearOperator(shape=(self.n_data, self.n_params),
                              matvec=matvec, rmatvec=rmatvec, dtype=float)


def hessian_diagonal(sim, model, std, probes=12, seed=1):
    """Estimate diag(J'W'WJ) with random +-1 vectors, one jtvec for each."""
    rng = np.random.default_rng(seed)
    jac = sim.jacobian(model)
    return np.mean([jac.rmatvec(rng.choice([-1.0, 1.0], sim.n_data)/std)**2
                    for _ in range(probes)], axis=0)
