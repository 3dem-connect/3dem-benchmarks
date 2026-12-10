#!/usr/bin/env bash

# ============================================================================
# 3D-EM forward benchmark (AMT): job submission
#
# Usage (from the fm_mt directory):
#   bash scripts/submit.sh <stage>
#
#   pilot   3d_f1 at p2: memory and time of one p2 solve
#   1d      1d_f<F> at p1 and p2: layered model against reference/mt_1d.h5
#   3d      3d_f<F> at p1 and p2: benchmark responses
#
# Nodes: NODES_P1 (default 2) and NODES_P2 (default 8).
# ============================================================================

set -euo pipefail

STAGE="${1:?usage: submit.sh pilot|1d|3d}"
FREQS="1 10 100 1000 10000"
NODES_P1="${NODES_P1:-2}"
NODES_P2="${NODES_P2:-8}"

submit() {
    local tag="$1" order="$2" nodes="$3"
    if [[ ! -f "outputs/input_${tag}.h5" ]]; then
        echo "ERROR: outputs/input_${tag}.h5 not found; build it with (from the repository root)" >&2
        echo "  bash 3dem-benchmarks/00_forward_model/run/petgem/fm_mt/scripts/build_bundles.sh" >&2
        exit 1
    fi
    echo "sbatch -N ${nodes} scripts/run_fm.slurm ${tag} ${order}"
    sbatch -N "${nodes}" scripts/run_fm.slurm "${tag}" "${order}"
}

case "${STAGE}" in
  pilot) submit 3d_f1 2 "${NODES_P2}" ;;
  1d|3d) for F in ${FREQS}; do
             submit "${STAGE}_f${F}" 1 "${NODES_P1}"
             submit "${STAGE}_f${F}" 2 "${NODES_P2}"
         done ;;
  *) echo "ERROR: unknown stage ${STAGE}" >&2; exit 1 ;;
esac
