#!/usr/bin/env bash
# Pilot: one evaluation of the starting model, MT and CSEM, flat and topography meshes.
# Submit from 01_secret_model/run/petgem:
#   bash scripts/submit_pilot.sh

set -euo pipefail

for KIND in mt csem; do
    for MODEL in flat topo; do
        sbatch -N "${NODES:-4}" -J "pilot_${KIND}_${MODEL}" scripts/run_im.slurm "${KIND}" "${MODEL}" pilot -im_max_iter 0
    done
done
