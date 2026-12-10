#!/usr/bin/env python3
# --------------------------------------------------------------------------
# write_results.py - PETGEM results of the 3D-EM forward benchmark in the
# benchmark data format (00_forward_model/utils/writers_responses.py).
#
# A kernel is written only when its validation report
# (<case>/outputs/validation_<kind>.json, written by <case>/scripts/postprocess.py)
# says it passed.
#
#   csem  fm_csem/outputs/responses_3d_f<F>_p<P>.h5
#         -> csem_results/petgem/<DATE>_Et_p<P>_direct_Rx0<i>_Tx0<j>.dat
#   amt   fm_mt/outputs/responses_3d_f<F>_p<P>.h5
#         -> amt_results/petgem/<DATE>_MT_p<P>_direct_Rx0<i>.dat
#   tem   fm_tdcsem/outputs/responses_3d_p<P>.h5
#         -> tem_results/petgem/<DATE>_BDF2_p<P>_direct_Rx0<i>_Tx0<j>.dat
#
# Values are in the benchmark convention (see bench.py): x, y, z up,
# exp(+i w t), E in V/m, H in A/m, dB/dt in T/s, Z = E/H in ohm, 1 A.
# TEM is the step-on response at the 41 benchmark times.
#
# Usage (from 00_forward_model/run/petgem; needs h5py, petsc4py):
#   python3 shared/scripts/write_results.py [-kinds csem amt tem] [-orders 2] [-date DD_MM_YYYY]
# --------------------------------------------------------------------------
import argparse
import datetime
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
from writers_responses import write_amt, write_csem, write_tem  # noqa: E402

CASES = {"csem": "fm_csem", "amt": "fm_mt", "tem": "fm_tdcsem"}
REPORTS = {"csem": "validation_csem.json", "amt": "validation_mt.json", "tem": "validation_tem.json"}


def setup_receivers():
    """Receiver coordinates of the patches as evaluated (0.1 m below the surface)."""
    rx = bench.receivers()
    return {p: rx[sl] for p, sl in bench.PATCHES.items()}


def outputs(kind):
    return os.path.join(bench.PKG, CASES[kind], "outputs")


def result_dir(kind):
    path = os.path.join(bench.FORWARD, f"{kind}_results", "petgem")
    os.makedirs(path, exist_ok=True)
    return path


def require_files(paths):
    missing = [p for p in paths if not os.path.exists(p)]
    if missing:
        raise FileNotFoundError("missing responses: " + ", ".join(os.path.relpath(p, bench.PKG) for p in missing))


def write_csem_results(order, date, rx):
    paths = [os.path.join(outputs("csem"), f"responses_3d_f{f:g}_p{order}.h5") for f in bench.FREQUENCIES]
    require_files(paths)
    runs = [bench.read_csem(p) for p in paths]
    written = []
    for patch, sl in bench.PATCHES.items():
        for tx in bench.TRANSMITTERS:
            data = np.stack([r[tx][sl] for r in runs], axis=0)
            name = os.path.join(result_dir("csem"), f"{date}_Et_p{order}_direct_Rx{patch:02d}_Tx{tx:02d}.dat")
            write_csem(name, data, bench.FREQUENCIES, rx[patch], tx_id=tx)
            written.append(name)
    return written


def write_amt_results(order, date, rx):
    paths = [os.path.join(outputs("amt"), f"responses_3d_f{f:g}_p{order}.h5") for f in bench.FREQUENCIES]
    require_files(paths)
    runs = [bench.read_mt(p) for p in paths]
    written = []
    for patch, sl in bench.PATCHES.items():
        data = np.stack([r[sl] for r in runs], axis=0)
        name = os.path.join(result_dir("amt"), f"{date}_MT_p{order}_direct_Rx{patch:02d}.dat")
        write_amt(name, data, bench.FREQUENCIES, rx[patch])
        written.append(name)
    return written


def write_tem_results(order, date, rx):
    path = os.path.join(outputs("tem"), f"responses_3d_p{order}.h5")
    require_files([path])
    times = np.loadtxt(os.path.join(bench.PKG, "fm_tdcsem", "survey", "times.txt"), comments="#")
    run = bench.read_tem(path, times)
    written = []
    for patch, sl in bench.PATCHES.items():
        for tx in bench.TRANSMITTERS:
            name = os.path.join(result_dir("tem"), f"{date}_BDF2_p{order}_direct_Rx{patch:02d}_Tx{tx:02d}.dat")
            write_tem(name, run[tx][:, sl], times, rx[patch])
            written.append(name)
    return written


WRITERS = {"csem": write_csem_results, "amt": write_amt_results, "tem": write_tem_results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-kinds", nargs="+", choices=list(CASES), default=list(CASES))
    parser.add_argument("-orders", nargs="+", type=int, default=[2])
    parser.add_argument("-date", default=datetime.date.today().strftime("%d_%m_%Y"))
    args = parser.parse_args()

    rx = setup_receivers()
    status = 0
    for kind in args.kinds:
        report = os.path.join(outputs(kind), REPORTS[kind])
        if not os.path.exists(report):
            print(f"{kind}: {os.path.relpath(report, bench.PKG)} not found - run scripts/postprocess.py of "
                  f"{CASES[kind]} first; nothing written")
            status = 1
            continue
        if not bench.read_validation(report).get("passed"):
            print(f"{kind}: validation not passed ({os.path.relpath(report, bench.PKG)}); nothing written")
            status = 1
            continue
        for order in args.orders:
            try:
                for name in WRITERS[kind](order, args.date, rx):
                    print(f"{kind} p{order}: wrote {os.path.relpath(name, bench.FORWARD)}")
            except FileNotFoundError as err:
                print(f"{kind} p{order}: {err}")
                status = 1
    sys.exit(status)


if __name__ == "__main__":
    main()
