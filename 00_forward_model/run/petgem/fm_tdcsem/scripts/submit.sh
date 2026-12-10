#!/usr/bin/env bash

# ============================================================================
# 3D-EM forward benchmark (TEM): job submission
#
# Usage (from the fm_tdcsem directory):
#   bash scripts/submit.sh <stage>
#
#   1d   1d at p1 and p2: layered model against reference/tem_1d.h5
#   3d   3d at p1 and p2: benchmark responses
#
# Nodes: NODES_P1 (default 2) and NODES_P2 (default 10).
# ============================================================================

set -euo pipefail

STAGE="${1:?usage: submit.sh 1d|3d}"
NODES_P1="${NODES_P1:-2}"
NODES_P2="${NODES_P2:-10}"

submit() {
    local tag="$1" order="$2" nodes="$3"
    if [[ ! -f "outputs/input_${tag}.h5" ]]; then
        echo "ERROR: outputs/input_${tag}.h5 not found; build it with (from the repository root)" >&2
        echo "  bash 3dem-benchmarks/00_forward_model/run/petgem/fm_tdcsem/scripts/build_bundles.sh" >&2
        exit 1
    fi
    echo "sbatch -N ${nodes} scripts/run_fm.slurm ${tag} ${order}"
    sbatch -N "${nodes}" scripts/run_fm.slurm "${tag}" "${order}"
}

case "${STAGE}" in
  1d|3d) submit "${STAGE}" 1 "${NODES_P1}"; submit "${STAGE}" 2 "${NODES_P2}" ;;
  *) echo "ERROR: unknown stage ${STAGE}" >&2; exit 1 ;;
esac
