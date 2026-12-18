#!/usr/bin/env bash
# MT (1-256 Hz) and CSEM (1-1024 Hz) inversions, topography mesh.
# Submit from 01_secret_model/run/petgem:
#   bash scripts/submit_inversion.sh

set -euo pipefail

for JOB in "mt topo_256hz" "csem topo"; do
    read -r KIND MODEL <<< "${JOB}"
    sbatch -N "${NODES:-4}" -t 1-00:00:00 -J "inv_${KIND}" scripts/run_im.slurm "${KIND}" "${MODEL}" inv \
        -options_file configs/params_inversion.txt
done
