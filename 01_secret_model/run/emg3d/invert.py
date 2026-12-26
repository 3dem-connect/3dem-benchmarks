"""Run the inversion; every iteration is saved in results/<name>.npz."""
import argparse
import time
import warnings

import inversion_ideas as ii
import numpy as np
from scipy.sparse import diags_array

import secret_model as sm

warnings.filterwarnings("ignore", message="Conjugate gradient",
                        category=ii.errors.ConvergenceWarning)


def blocks(grid, res):
    """Synthetic test model: a conductive and a resistive block."""
    x, y, z = np.meshgrid(grid.cell_centers_x, grid.cell_centers_y,
                          grid.cell_centers_z, indexing="ij")
    deep = (z < -150) & (z > -500) & (abs(y) < 600)
    res = res.copy()
    res[deep & (x > -1200) & (x < -400)] = 10
    res[deep & (x > 400) & (x < 1200)] = 1000
    return res


def rms_table(sim, pred, d_obs, d_std):
    """RMS per component (rows) and frequency (columns)."""
    r = sim.to_complex((pred - d_obs)/d_std)
    comp = sm.components(sim.simulation.survey)
    return {c: np.sqrt(np.nanmean(abs(r[:, comp == c])**2, axis=(0, 1))/2)
            for c in sm.COMPONENTS}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--freqs", type=float, nargs="+", default=[4, 16, 64])
    p.add_argument("--every", type=int, default=2)
    p.add_argument("--width", type=float, default=200)
    p.add_argument("--rho", type=float, default=100)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--maxiter", type=int, default=12)
    p.add_argument("--cg", type=int, default=12)
    p.add_argument("--beta", type=float, default=30)
    p.add_argument("--cooling", type=float, default=3)
    p.add_argument("--floor-e", type=float, default=0.10)
    p.add_argument("--floor-b", type=float, default=0.05)
    p.add_argument("--synthetic", action="store_true")
    a = p.parse_args()

    t0 = time.time()
    sm.OUT.mkdir(exist_ok=True)
    sm.persistent_pool(a.workers)
    guard = sm.MemoryGuard()

    survey = sm.create_survey(a.freqs, every=a.every, floor_e=a.floor_e,
                              floor_b=a.floor_b)
    grid = sm.model_grid(a.width)
    start = sm.start_model(grid, a.rho)
    esim = sm.create_simulation(survey, grid, start, a.workers)
    sim = sm.Simulation(esim, start)
    m0 = np.full(sim.n_params, np.log(a.rho))
    std = survey.standard_deviation.data
    d_obs, d_std = (sim.to_real(survey.data.observed.data),
                    np.tile(std[sim.finite], 2))

    true = None
    if a.synthetic:  # Same mask and (absolute) errors as the real data
        true = blocks(grid, start)
        d_obs = sim(np.log(true.ravel("F")[sim.active]))
        d_obs = d_obs + d_std*np.random.default_rng(7).normal(size=d_obs.size)

    print(f"{sim.n_data} data, {sim.n_params} cells, {a.freqs} Hz", flush=True)
    misfit = ii.DataMisfit(d_obs, d_std, sim)

    def report(m, i):
        table = rms_table(sim, sim(m), d_obs, d_std)
        rho = np.exp(m)
        print(f"It {i:2d}: rms {np.sqrt(misfit.chi_factor(m)):6.2f}; "
              f"rho {rho.min():.3g}-{rho.max():.3g}; "
              + "; ".join(f"{c} " + "/".join(f"{v:.1f}" for v in r)
                          for c, r in table.items())
              + f"; {(time.time()-t0)/60:.1f} min; {guard.peak:.1f} GB; "
              + str(sim.calls), flush=True)

    report(m0, 0)

    # Sensitivity weights (per volume), from random vectors
    volumes = grid.cell_volumes[sim.active]
    diag = sm.hessian_diagonal(sim, m0, d_std)
    sens = np.sqrt(diag)/volumes
    weights = np.clip(np.sqrt(sens/np.percentile(sens, 99)), 0.02, 1)
    reg = ii.create_tikhonov_regularization(
        grid, active_cells=sim.active, cell_weights=weights,
        reference_model=m0, alpha_s=1e-6, alpha_x=1.0, alpha_y=1.0,
        alpha_z=1.0)

    # Starting beta relative to the ratio of the traces of the two Hessians
    hr = reg.hessian(m0)
    beta0 = a.beta*2*diag.sum()/hr.diagonal().sum()
    beta = ii.hyperparams.CooledMultiplier(beta0, cooling_factor=a.cooling)
    print(f"beta0 {beta0:.3g}; weights median {np.median(weights):.3f}; "
          f"diag max/median {diag.max():.3g}/{np.median(diag):.3g}", flush=True)

    precond = diags_array(1/(2*diag + beta0/8*hr.diagonal()))
    inversion = ii.Inversion(
        misfit + beta*reg, m0,
        minimizer=ii.minimize.GaussNewtonConjugateGradient(
            maxiter=1, cg_rtol=0.1, cg_kwargs={"maxiter": a.cg}),
        minimizer_kwargs={"preconditioner": precond},
        directives=[beta.update],
        stopping_criterion=(ii.conditions.ModelChanged(rtol=1e-4)
                            | ii.conditions.ChiTarget(misfit)),
        max_iterations=a.maxiter, log=False)

    models = [m0]
    for m in inversion:
        if inversion.counter == 0:
            continue
        models.append(m.copy())
        report(m, inversion.counter)
        np.savez_compressed(
            sm.OUT/f"{a.name}.npz", models=np.array(models), diag=diag,
            d_obs=d_obs, d_std=d_std, pred=sim(m), finite=sim.finite,
            res=np.exp(sim.log_res(m)), start=start, args=str(vars(a)),
            true=start if true is None else true)
    print(f"Done: {(time.time()-t0)/60:.1f} min, peak {guard.peak:.1f} GB")


if __name__ == "__main__":
    main()
