#!/usr/bin/env python3
# --------------------------------------------------------------------------
# postprocess.py - validation of the fm.tdcsem runs of the 3D-EM benchmark.
#
# The responses are interpolated (linear in log t) to the 41 benchmark times
# of survey/times.txt.
#
# Checks, each run when its responses are present in outputs/:
#   1d       responses_1d_p<P>.h5 against reference/tem_1d.h5 (empymod step-on,
#            Rx01), receivers >= 50 m from the wires, values >= 1 % of the maximum
#            of the field (E or dB/dt) of the transmitter at each time; median misfit per decade; passes when the
#            median misfit of Ex, Ey, dBx, dBy and dBz over [1e-4, -t_gate] s
#            is below -tolerance (%) at p2 for both transmitters
#   custemx  responses_3d_p2.h5 against custemx RA_p2 (reported, not gated)
#   order    responses_3d_p1.h5 against p2 (reported, not gated)
#
# Writes outputs/validation_tem.json (read by shared/scripts/write_results.py),
# outputs/validation_tem.txt and outputs/figures/tem_*.png.
#
# Usage (from the fm_tdcsem directory; needs h5py, petsc4py, matplotlib):
#   python3 scripts/postprocess.py [-tolerance 3] [-t_gate 0.1]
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
GATED = ("Ex", "Ey", "dBx", "dBy", "dBz")
FLOOR = 1.0e-2
DECADES = [(1e-4, 1e-3), (1e-3, 1e-2), (1e-2, 1e-1), (1e-1, 1.0 + 1e-9)]


def times():
    return np.loadtxt(os.path.join(CASE, "survey", "times.txt"), comments="#")


def responses(tag, order):
    path = os.path.join(OUT, f"responses_{tag}_p{order}.h5")
    return bench.read_tem(path, times()) if os.path.exists(path) else None


def reference():
    """1D step-on reference {tx: (Nt, Nr, 6)} and its rows of survey/receivers.txt."""
    with h5py.File(os.path.join(CASE, "reference", "tem_1d.h5"), "r") as h:
        return ({tx: np.asarray(h[f"Tx{tx:02d}/data"]) for tx in bench.TRANSMITTERS},
                np.asarray(h["receiver_index"]))


def misfit_series(a, b, mask, tsel, scale=None):
    """Median misfit (%) over receivers of mask and times of tsel; floor * scale[j] at time j."""
    e = []
    for j in np.flatnonzero(tsel):
        m = bench.misfit(a[j], b[j], mask, FLOOR, scale[j] if scale is not None else None)
        if m["n"]:
            e.append(m["median"])
    return float(np.median(e)) if e else float("nan")


def check_1d(report, lines, tolerance, t_gate):
    t = times()
    ref, idx = reference()
    mask = bench.far_mask(bench.receivers("fm_tdcsem"))[idx]
    rows, passed, found = [], True, False
    for order in (1, 2):
        r = responses("1d", order)
        if r is None:
            if order == 2:
                passed = False
            continue
        found = True
        for tx in bench.TRANSMITTERS:
            for c, name in enumerate(bench.TEM_COMPONENTS):
                row = [f"p{order}", f"Tx{tx:02d}", name]
                k = 3 * (c // 3)
                scale = np.max(np.abs(ref[tx][:, mask, k:k + 3]), axis=(1, 2))
                for t0, t1 in DECADES:
                    row.append(f"{misfit_series(r[tx][:, idx, c], ref[tx][..., c], mask, (t >= t0) & (t < t1), scale):.2f}")
                gate = misfit_series(r[tx][:, idx, c], ref[tx][..., c], mask, (t >= 1e-4) & (t <= t_gate), scale)
                row.append(f"{gate:.2f}")
                if order == 2 and name in GATED and np.isfinite(gate) and not gate < tolerance:
                    passed = False
                rows.append(row)
    lines.append("1D check against empymod (step-on): median misfit (%) per decade, receivers >= 50 m from the wires")
    lines.append(bench.print_table(rows, ["order", "Tx", "comp"] + [f"[{a:g},{b:.0e})" for a, b in DECADES]
                                   + [f"[1e-4,{t_gate:g}]"]))
    report["1d"] = {"tolerance": tolerance, "t_gate": t_gate, "components": list(GATED), "passed": bool(passed and found)}


def compare_custemx(report, lines):
    from readers_responses import read_tem
    t = times()
    r = responses("3d", 2)
    if r is None:
        return
    mask = bench.far_mask(bench.receivers("fm_tdcsem"))
    rows, stats = [], {}
    for tx in bench.TRANSMITTERS:
        for patch, sl in bench.PATCHES.items():
            path = bench.custemx_file("tem", "RA_p2_direct", patch, tx)
            if not os.path.exists(path):
                continue
            cx = read_tem(path)["data"]
            for c, name in enumerate(bench.TEM_COMPONENTS):
                row = [f"Tx{tx:02d}", f"Rx{patch:02d}", name]
                k = 3 * (c // 3)
                scale = np.max(np.abs(cx[:, mask[sl], k:k + 3]), axis=(1, 2))
                for t0, t1 in DECADES:
                    v = misfit_series(r[tx][:, sl, c], cx[..., c], mask[sl], (t >= t0) & (t < t1), scale)
                    row.append(f"{v:.2f}")
                    stats[f"Tx{tx:02d}_Rx{patch:02d}_{name}_{t0:g}"] = v
                rows.append(row)
    lines.append("\nPETGEM p2 against custemx RA_p2: median difference (%) per decade")
    lines.append(bench.print_table(rows, ["Tx", "Rx", "comp"] + [f"[{a:g},{b:.0e})" for a, b in DECADES]))
    report["custemx"] = stats


def compare_orders(lines):
    t = times()
    p1, p2 = responses("3d", 1), responses("3d", 2)
    if p1 is None or p2 is None:
        return
    mask = bench.far_mask(bench.receivers("fm_tdcsem"))
    rows = []
    for tx in bench.TRANSMITTERS:
        for c, name in enumerate(bench.TEM_COMPONENTS):
            k = 3 * (c // 3)
            scale = np.max(np.abs(p2[tx][:, mask, k:k + 3]), axis=(1, 2))
            rows.append([f"Tx{tx:02d}", name] + [f"{misfit_series(p1[tx][..., c], p2[tx][..., c], mask, (t >= a) & (t < b), scale):.2f}"
                                                 for a, b in DECADES])
    lines.append("\nBenchmark model, p1 against p2: median difference (%) per decade")
    lines.append(bench.print_table(rows, ["Tx", "comp"] + [f"[{a:g},{b:.0e})" for a, b in DECADES]))


def figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from readers_responses import read_tem
    os.makedirs(os.path.join(OUT, "figures"), exist_ok=True)
    t = times()
    rx = bench.receivers("fm_tdcsem")
    ref, idx = reference()
    pos = {int(i): k for k, i in enumerate(idx)}
    runs = {lab: responses(m, p) for lab, m, p in (("PETGEM p2", "3d", 2), ("PETGEM p1", "3d", 1),
                                                   ("PETGEM 1D model p2", "1d", 2))}
    if all(v is None for v in runs.values()):
        return
    sites = [int(np.argmin(np.hypot(rx[:151, 0] - x, rx[:151, 1]))) for x in (-1000.0, -300.0, 300.0, 1000.0)]
    for tx in bench.TRANSMITTERS:
        path = bench.custemx_file("tem", "RA_p2_direct", 1, tx)
        cx = read_tem(path)["data"] if os.path.exists(path) else None
        fig, axes = plt.subplots(len(sites), 6, figsize=(18, 3 * len(sites)), sharex=True)
        for i, s in enumerate(sites):
            for c in range(6):
                ax = axes[i, c]
                for lab, r in runs.items():
                    if r is not None:
                        ax.loglog(t, np.abs(r[tx][:, s, c]), label=lab)
                if cx is not None:
                    ax.loglog(t, np.abs(cx[:, s, c]), "k--", lw=1, label="custemx RA p2")
                if s in pos:
                    ax.loglog(t, np.abs(ref[tx][:, pos[s], c]), ":", color="0.4", label="empymod 1D")
                ax.set_title(f"|{bench.TEM_COMPONENTS[c]}|, x = {rx[s, 0]:g} m", fontsize=8)
                ax.grid(alpha=0.3)
        axes[0, 0].legend(fontsize=6)
        for ax in axes[-1]:
            ax.set_xlabel("t (s)")
        fig.suptitle(f"TEM step-on, Rx01, Tx{tx:02d}")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "figures", f"tem_Tx{tx:02d}.png"), dpi=100)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-tolerance", type=float, default=3.0, help="1D median misfit gate (%%)")
    parser.add_argument("-t_gate", type=float, default=0.1, help="last time of the 1D gate (s)")
    parser.add_argument("-no_figures", action="store_true")
    args = parser.parse_args()

    report, lines = {}, []
    check_1d(report, lines, args.tolerance, args.t_gate)
    compare_custemx(report, lines)
    compare_orders(lines)
    report["passed"] = report["1d"]["passed"]
    lines.append(f"\nValidation {'PASSED' if report['passed'] else 'NOT PASSED'}")
    text = "\n".join(lines)
    print(text)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "validation_tem.txt"), "w") as f:
        f.write(text + "\n")
    bench.write_validation(os.path.join(OUT, "validation_tem.json"), report)
    if not args.no_figures:
        figures()
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
