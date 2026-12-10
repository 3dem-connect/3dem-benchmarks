#!/usr/bin/env python3
# --------------------------------------------------------------------------
# postprocess.py - validation of the fm.csem runs of the 3D-EM benchmark.
#
# Checks, each run when its responses are present in outputs/:
#   grouping  responses_dip_f1_p1.h5 summed per transmitter against
#             responses_3d_f1_p1.h5 (max difference / max |field| < 1e-6)
#   1d        responses_1d_f<F>_p<P>.h5 against reference/csem_1d.h5 (empymod),
#             receivers >= 50 m from the wires, values >= 1 % of the maximum
#             of the field (E or H) of the transmitter; passes when the median
#             misfit of Ex, Ey, Hx, Hy and Hz is below -tolerance (%) at p2 for
#             every frequency and transmitter (components without values above
#             the floor are not gated)
#   custemx   responses_3d_f<F>_p2.h5 against the custemx Et_p2 results
#             (reported, not gated)
#   order     responses_3d_f<F>_p1.h5 against p2 (reported, not gated)
#
# Writes outputs/validation_csem.json (read by shared/scripts/write_results.py),
# outputs/validation_csem.txt and outputs/figures/csem_*.png.
#
# Usage (from the fm_csem directory; needs h5py, petsc4py, matplotlib):
#   python3 scripts/postprocess.py [-tolerance 3]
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
GATED = ("Ex", "Ey", "Hx", "Hy", "Hz")
FLOOR = 1.0e-2


def responses(tag, order):
    path = os.path.join(OUT, f"responses_{tag}_p{order}.h5")
    return bench.read_csem(path) if os.path.exists(path) else None


def check_grouping(report, lines):
    single, grouped = responses("dip_f1", 1), responses("3d_f1", 1)
    if single is None or grouped is None:
        lines.append("grouping: responses_dip_f1_p1.h5 / responses_3d_f1_p1.h5 missing, skipped")
        return
    keys = sorted(single)
    split = {1: keys[:100], 2: keys[100:]}
    worst = 0.0
    for tx in bench.TRANSMITTERS:
        total = sum(single[k] for k in split[tx])
        err = np.max(np.abs(total - grouped[tx]), axis=0) / np.max(np.abs(grouped[tx]), axis=0)
        worst = max(worst, float(np.max(err)))
        lines.append(f"grouping Tx{tx:02d}: max difference / max |field| per component "
                     + " ".join(f"{c} {e:.1e}" for c, e in zip(bench.CSEM_COMPONENTS, err)))
    report["grouping"] = {"max_error": worst, "passed": bool(worst < 1e-6)}


def check_1d(report, lines, tolerance):
    with h5py.File(os.path.join(CASE, "reference", "csem_1d.h5"), "r") as h:
        freqs = np.asarray(h["frequencies"])
        ref = {tx: np.asarray(h[f"Tx{tx:02d}/data"]) for tx in bench.TRANSMITTERS}
    mask = bench.far_mask(bench.receivers())
    rows, passed, found = [], True, False
    for order in (1, 2):
        for jf, f in enumerate(freqs):
            r = responses(f"1d_f{f:g}", order)
            if r is None:
                if order == 2:
                    passed = False
                continue
            found = True
            for tx in bench.TRANSMITTERS:
                row = [f"p{order}", f"{f:g}", f"Tx{tx:02d}"]
                for c, name in enumerate(bench.CSEM_COMPONENTS):
                    m = bench.misfit(r[tx][:, c], ref[tx][jf, :, c], mask, FLOOR,
                                     bench.field_scale(ref[tx][jf], mask, c))
                    row.append(f"{m['median']:.2f}/{m['p90']:.2f}" if m["n"] else "-")
                    if order == 2 and name in GATED and m["n"] and not m["median"] < tolerance:
                        passed = False
                rows.append(row)
    lines.append("\n1D check against empymod: median/p90 misfit (%) at receivers >= 50 m from the wires")
    lines.append(bench.print_table(rows, ["order", "f (Hz)", "Tx"] + list(bench.CSEM_COMPONENTS)))
    report["1d"] = {"tolerance": tolerance, "components": list(GATED), "passed": bool(passed and found)}


def compare_custemx(report, lines):
    sys.path.insert(0, os.path.join(bench.FORWARD, "utils"))
    from readers_responses import read_csem
    rx = bench.receivers()
    mask = bench.far_mask(rx)
    rows = []
    stats = {}
    for jf, f in enumerate(bench.FREQUENCIES):
        r = responses(f"3d_f{f:g}", 2)
        if r is None:
            continue
        for tx in bench.TRANSMITTERS:
            for patch, sl in bench.PATCHES.items():
                path = bench.custemx_file("csem", "Et_p2_direct", patch, tx)
                if not os.path.exists(path):
                    continue
                cx = read_csem(path)["data"][jf]
                row = [f"{f:g}", f"Tx{tx:02d}", f"Rx{patch:02d}"]
                for c, name in enumerate(bench.CSEM_COMPONENTS):
                    m = bench.misfit(r[tx][sl, c], cx[:, c], mask[sl], FLOOR, bench.field_scale(cx, mask[sl], c))
                    row.append(f"{m['median']:.2f}/{m['p90']:.2f}" if m["n"] else "-")
                    stats[f"{f:g}_Tx{tx:02d}_Rx{patch:02d}_{name}"] = m
                rows.append(row)
    if rows:
        lines.append("\nPETGEM p2 against custemx Et_p2: median/p90 difference (%), receivers >= 50 m from the wires")
        lines.append(bench.print_table(rows, ["f (Hz)", "Tx", "Rx"] + list(bench.CSEM_COMPONENTS)))
    report["custemx"] = stats


def compare_orders(report, lines):
    mask = bench.far_mask(bench.receivers())
    rows = []
    for f in bench.FREQUENCIES:
        p1, p2 = responses(f"3d_f{f:g}", 1), responses(f"3d_f{f:g}", 2)
        if p1 is None or p2 is None:
            continue
        for tx in bench.TRANSMITTERS:
            row = [f"{f:g}", f"Tx{tx:02d}"]
            for c in range(6):
                m = bench.misfit(p1[tx][:, c], p2[tx][:, c], mask, FLOOR, bench.field_scale(p2[tx], mask, c))
                row.append(f"{m['median']:.2f}" if m["n"] else "-")
            rows.append(row)
    if rows:
        lines.append("\nBenchmark model, p1 against p2: median difference (%)")
        lines.append(bench.print_table(rows, ["f (Hz)", "Tx"] + list(bench.CSEM_COMPONENTS)))


def figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, os.path.join(bench.FORWARD, "utils"))
    from readers_responses import read_csem
    os.makedirs(os.path.join(OUT, "figures"), exist_ok=True)
    rx = bench.receivers()
    sl = bench.PATCHES[1]
    x = rx[sl, 0]
    with h5py.File(os.path.join(CASE, "reference", "csem_1d.h5"), "r") as h:
        ref = {tx: np.asarray(h[f"Tx{tx:02d}/data"]) for tx in bench.TRANSMITTERS}
    for jf, f in enumerate(bench.FREQUENCIES):
        runs = {lab: responses(f"{m}_f{f:g}", p) for lab, m, p in
                (("PETGEM p2", "3d", 2), ("PETGEM p1", "3d", 1), ("PETGEM 1D model p2", "1d", 2))}
        if all(v is None for v in runs.values()):
            continue
        for tx in bench.TRANSMITTERS:
            fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=True)
            cx_path = bench.custemx_file("csem", "Et_p2_direct", 1, tx)
            cx = read_csem(cx_path)["data"][jf] if os.path.exists(cx_path) else None
            for c, ax in enumerate(axes.ravel()):
                for lab, r in runs.items():
                    if r is not None:
                        ax.semilogy(x, np.abs(r[tx][sl, c]), label=lab)
                if cx is not None:
                    ax.semilogy(x, np.abs(cx[:, c]), "k--", lw=1, label="custemx Et p2")
                ax.semilogy(x, np.abs(ref[tx][jf, sl, c]), ":", color="0.4", label="empymod 1D")
                ax.set_title(f"|{bench.CSEM_COMPONENTS[c]}|")
                ax.grid(alpha=0.3)
            for ax in axes[1]:
                ax.set_xlabel("x (m)")
            axes[0, 0].legend(fontsize=7)
            fig.suptitle(f"CSEM, Rx01 profile, Tx{tx:02d}, {f:g} Hz")
            fig.tight_layout()
            fig.savefig(os.path.join(OUT, "figures", f"csem_f{f:g}_Tx{tx:02d}.png"), dpi=110)
            plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-tolerance", type=float, default=3.0, help="1D median misfit gate (%%)")
    parser.add_argument("-no_figures", action="store_true")
    args = parser.parse_args()

    report, lines = {}, []
    check_grouping(report, lines)
    check_1d(report, lines, args.tolerance)
    compare_custemx(report, lines)
    compare_orders(report, lines)
    report["passed"] = bool(report.get("grouping", {}).get("passed") and report["1d"]["passed"])
    lines.append(f"\nValidation {'PASSED' if report['passed'] else 'NOT PASSED'} "
                 f"(grouping {report.get('grouping', {}).get('passed')}, 1D {report['1d']['passed']})")
    text = "\n".join(lines)
    print(text)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "validation_csem.txt"), "w") as f:
        f.write(text + "\n")
    bench.write_validation(os.path.join(OUT, "validation_csem.json"), report)
    if not args.no_figures:
        figures()
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
