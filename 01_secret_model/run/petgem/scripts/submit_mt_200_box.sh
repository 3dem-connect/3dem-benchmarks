#!/usr/bin/env bash
# MT inversion (1-256 Hz), topography mesh, 200 ohm-m start, free cells in |x|, |y| <= 4 km, z >= -3 km.
# Submit from 01_secret_model/run/petgem:
#   bash scripts/submit_mt_200_box.sh

set -euo pipefail

sbatch -N "${NODES:-4}" -t 1-00:00:00 -J inv_mt_200_box scripts/run_im.slurm mt topo_256hz_rho200 inv_box \
    -options_file configs/params_inversion.txt -im_gtol 1e-6 -im_rms_tol 1.0 -im_max_iter 120 \
    -im_mt_core_box -4000,4000,-4000,4000,-3000,1000
