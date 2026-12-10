#!/usr/bin/env python3
# --------------------------------------------------------------------------
# postprocess.py - validation of the fm.mt runs of the 3D-EM benchmark.
#
# Checks, each run when its responses are present in outputs/:
#   1d       responses_1d_f<F>_p<P>.h5 against the analytic impedance of
#            reference/mt_1d.h5: median apparent-resistivity misfit (%) and
#            phase misfit (deg) of Zxy and Zyx, and max(|Zxx|, |Zyy|) / |Zxy|
#            and max |T|; passes when, at p2 and every frequency, the
#            resistivity misfit is below -tolerance (%) and the phase misfit
#            below -phase_tolerance (deg)
#   custemx  responses_3d_f<F>_p2.h5 against custemx MT_p2 (reported, not gated)
#   order    responses_3d_f<F>_p1.h5 against p2 (reported, not gated)
#
# Writes outputs/validation_mt.json (read by shared/scripts/write_results.py),
# outputs/validation_mt.txt and outputs/figures/mt_*.png.
#
# Usage (from the fm_mt directory; needs h5py, petsc4py, matplotlib):
#   python3 scripts/postprocess.py [-tolerance 2] [-phase_tolerance 1]
# --------------------------------------------------------------------------
import argparse
import os
import sys

import h5py
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(CASE, "..", "shared", "scripts"))
import bench  # noqa: E402

OUT = os.path.join(CASE, "outputs")
MU0 = 4.0e-7 * np.pi


def responses(tag, order):
    path = os.path.join(OUT, f"responses_{tag}_p{order}.h5")
    return bench.read_mt(path) if os.path.exists(path) else None


def rho_phase(z, f):
    return np.abs(z) ** 2 / (2 * np.pi * f * MU0), np.degrees(np.angle(z))


def check_1d(report, lines, tolerance, phase_tolerance):
    with h5py.File(os.path.join(CASE, "reference", "mt_1d.h5"), "r") as h:
        freqs, zref = np.asarray(h["frequencies"]), np.asarray(h["Zxy"])
    rows, passed, found = [], True, False
    for order in (1, 2):
        for jf, f in enumerate(freqs):
            r = responses(f"1d_f{f:g}", order)
            if r is None:
                if order == 2:
                    passed = False
                continue
            found = True
            rho0, ph0 = rho_phase(zref[jf], f)
            row = [f"p{order}", f"{f:g}"]
            for c, sign in ((1, 1.0), (2, -1.0)):
                rho, ph = rho_phase(sign * r[:, c], f)
                drho = float(np.median(100 * np.abs(rho - rho0) / rho0))
                dph = float(np.median(np.abs(ph - ph0)))
                row += [f"{drho:.2f}", f"{dph:.2f}"]
                if order == 2 and not (drho < tolerance and dph < phase_tolerance):
                    passed = False
            diag = np.max(np.abs(r[:, [0, 3]])) / np.abs(zref[jf])
            row += [f"{diag:.1e}", f"{np.max(np.abs(r[:, 4:])):.1e}"]
            rows.append(row)
    lines.append("1D check against the analytic impedance: median misfit over all receivers")
    lines.append(bench.print_table(rows, ["order", "f (Hz)", "rho_xy %", "phi_xy deg", "rho_yx %", "phi_yx deg",
                                          "|Zdiag|/|Z1D|", "max|T|"]))
    report["1d"] = {"tolerance": tolerance, "phase_tolerance": phase_tolerance, "passed": bool(passed and found)}


def compare_custemx(report, lines):
    from readers_responses import read_amt
    rows, stats = [], {}
    for jf, f in enumerate(bench.FREQUENCIES):
        r = responses(f"3d_f{f:g}", 2)
        if r is None:
            continue
        for patch, sl in bench.PATCHES.items():
            path = bench.custemx_file("amt", "MT_p2_direct", patch)
            if not os.path.exists(path):
                continue
            cx = read_amt(path)["data"][jf]
            row = [f"{f:g}", f"Rx{patch:02d}"]
            for c in (1, 2):
                rho, ph = rho_phase(r[sl, c], f)
                rho_c, ph_c = rho_phase(cx[:, c], f)
                drho = float(np.median(100 * np.abs(rho - rho_c) / rho_c))
                dph = float(np.median(np.abs(ph - ph_c)))
                row += [f"{drho:.2f}", f"{dph:.2f}"]
                stats[f"{f:g}_Rx{patch:02d}_{bench.MT_COMPONENTS[c]}"] = {"rho": drho, "phase": dph}
            scale = np.max(np.abs(cx[:, 4:]))
            dt = float(np.median(np.abs(r[sl, 4:] - cx[:, 4:]))) / scale if scale > 0 else float("nan")
            row.append(f"{dt:.1e}")
            stats[f"{f:g}_Rx{patch:02d}_T"] = dt
            rows.append(row)
    if rows:
        lines.append("\nPETGEM p2 against custemx MT_p2: median difference")
        lines.append(bench.print_table(rows, ["f (Hz)", "Rx", "rho_xy %", "phi_xy deg", "rho_yx %", "phi_yx deg",
                                              "|dT|/max|T|"]))
    report["custemx"] = stats


def compare_orders(lines):
    rows = []
    for f in bench.FREQUENCIES:
        p1, p2 = responses(f"3d_f{f:g}", 1), responses(f"3d_f{f:g}", 2)
        if p1 is None or p2 is None:
            continue
        row = [f"{f:g}"]
        for c in (1, 2):
            row.append(f"{np.median(100 * np.abs(p1[:, c] - p2[:, c]) / np.abs(p2[:, c])):.2f}")
        rows.append(row)
    if rows:
        lines.append("\nBenchmark model, p1 against p2: median |Z| difference (%)")
        lines.append(bench.print_table(rows, ["f (Hz)", "Zxy", "Zyx"]))


def figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from readers_responses import read_amt
    os.makedirs(os.path.join(OUT, "figures"), exist_ok=True)
    rx = bench.receivers("fm_mt")
    sl = bench.PATCHES[1]
    x = rx[sl, 0]
    path = bench.custemx_file("amt", "MT_p2_direct", 1)
    cx = read_amt(path)["data"] if os.path.exists(path) else None
    for jf, f in enumerate(bench.FREQUENCIES):
        runs = {lab: responses(f"{m}_f{f:g}", p) for lab, m, p in
                (("PETGEM p2", "3d", 2), ("PETGEM p1", "3d", 1), ("PETGEM 1D model p2", "1d", 2))}
        if all(v is None for v in runs.values()):
            continue
        fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=True)
        for lab, r in list(runs.items()) + [("custemx MT p2", None if cx is None else cx[jf])]:
            if r is None:
                continue
            rr = r[sl] if lab != "custemx MT p2" else r
            style = {"ls": "--", "color": "k", "lw": 1} if lab.startswith("custemx") else {}
            for k, c in enumerate((1, 2)):
                rho, ph = rho_phase(rr[:, c], f)
                axes[0, k].semilogy(x, rho, label=lab, **style)
                axes[1, k].plot(x, ph, label=lab, **style)
            axes[0, 2].plot(x, rr[:, 4].real, label=lab, **style)
            axes[1, 2].plot(x, rr[:, 4].imag, label=lab, **style)
        for ax, t in zip(axes.ravel(), ["rho_xy (ohm-m)", "rho_yx (ohm-m)", "Re Tx", "phi_xy (deg)", "phi_yx (deg)",
                                        "Im Tx"]):
            ax.set_title(t)
            ax.grid(alpha=0.3)
        axes[0, 0].legend(fontsize=7)
        fig.suptitle(f"AMT, Rx01 profile, {f:g} Hz")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "figures", f"mt_f{f:g}.png"), dpi=110)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-tolerance", type=float, default=2.0, help="1D apparent-resistivity gate (%%)")
    parser.add_argument("-phase_tolerance", type=float, default=1.0, help="1D phase gate (deg)")
    parser.add_argument("-no_figures", action="store_true")
    args = parser.parse_args()

    report, lines = {}, []
    check_1d(report, lines, args.tolerance, args.phase_tolerance)
    compare_custemx(report, lines)
    compare_orders(lines)
    report["passed"] = report["1d"]["passed"]
    lines.append(f"\nValidation {'PASSED' if report['passed'] else 'NOT PASSED'}")
    text = "\n".join(lines)
    print(text)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "validation_mt.txt"), "w") as f:
        f.write(text + "\n")
    bench.write_validation(os.path.join(OUT, "validation_mt.json"), report)
    if not args.no_figures:
        figures()
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
