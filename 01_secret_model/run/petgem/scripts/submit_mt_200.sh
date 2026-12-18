#!/usr/bin/env bash
# MT inversion (1-256 Hz), topography mesh, 200 ohm-m start.
# Submit from 01_secret_model/run/petgem:
#   bash scripts/submit_mt_200.sh

set -euo pipefail

sbatch -N "${NODES:-4}" -t 1-00:00:00 -J inv_mt_200 scripts/run_im.slurm mt topo_256hz_rho200 inv \
    -options_file configs/params_inversion.txt -im_gtol 1e-6 -im_rms_tol 1.0
