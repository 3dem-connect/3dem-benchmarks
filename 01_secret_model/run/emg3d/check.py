"""Checks: data and signs, emg3d against empymod, transpose of the Jacobian."""
import sys
import time

import empymod
import numpy as np

import secret_model as sm


def main(freq):
    sm.persistent_pool(2)
    guard = sm.MemoryGuard()
    survey = sm.create_survey([freq])
    grid = sm.model_grid()
    res = sm.start_model(grid, 100)
    sim = sm.Simulation(sm.create_simulation(survey, grid, res, 2), res)
    m = np.full(sim.n_params, np.log(100))
    t = time.time()
    sim(m)
    print(f"{freq:g} Hz: {sim.n_data} data, {sim.n_params} cells, comp. mesh "
          f"{sm.comp_grid(freq).shape_cells}; forward {time.time()-t:.1f} s")

    # Half-space: emg3d against empymod, and against the data
    pred = sim.simulation.data.synthetic.data[..., 0]
    obs = survey.data.observed.data[..., 0]
    std = survey.standard_deviation.data[..., 0]
    comp = sm.components(survey)
    rec = np.array([r.coordinates for r in survey.receivers.values()])
    for c in sm.COMPONENTS:
        i = comp == c
        ref = np.array([empymod.bipole(
            src=[*w, 0.1, 0.1], rec=[rec[i, 0], rec[i, 1], sm.DEPTH,
                                     *sm.COMPONENTS[c][2:]],
            depth=0, res=[1e12, 100], freqtime=freq, srcpts=31, strength=1,
            mrec=c[0] == "B", epermH=[0, 0], verb=0) for w in sm.read_wires()])
        ok = np.isfinite(obs[:, i])
        p, o, s = pred[:, i][ok], obs[:, i][ok], std[:, i][ok]
        r = ref[:, :].reshape(4, -1)[ok]
        sign = np.sign(np.vdot(r, p).real)
        e = abs(p - sign*r)
        print(f"  {c}: kept {100*ok.mean():3.0f} %, sign to empymod {sign:+.0f},"
              f" |emg3d-empymod|/std median {np.median(e/s):.2f} "
              f"p90 {np.percentile(e/s, 90):.2f}; corr with data "
              f"{np.vdot(p/s, o/s).real/np.linalg.norm(p/s)/np.linalg.norm(o/s):+.2f}"
              f", rms {np.sqrt(np.mean(abs((p-o)/s)**2)/2):.1f}")

    # Dot-product test
    rng = np.random.default_rng(1)
    v = rng.normal(size=sim.n_params)
    w = rng.normal(size=sim.n_data)/np.tile(
        survey.standard_deviation.data[sim.finite], 2)
    jac = sim.jacobian(m)
    t = time.time()
    a = w @ (jac @ v)
    t1 = time.time()
    b = v @ jac.rmatvec(w)
    print(f"  w'Jv {a:.4f}, v'J'w {b:.4f}; jvec {t1-t:.1f} s, "
          f"jtvec {time.time()-t1:.1f} s; peak {guard.peak:.1f} GB")
    # Finite difference of the forward in the direction v
    h = 1e-2
    fd = w @ (sim(m + h*v) - sim(m - h*v))/(2*h)
    print(f"  finite difference {fd:.4f}")


if __name__ == "__main__":
    main(float(sys.argv[1]))
