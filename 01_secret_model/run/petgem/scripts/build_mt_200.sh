#!/usr/bin/env bash
# MT bundle, 1-256 Hz, topography mesh, 200 ohm-m start.
# Run from the PETGEM root in the petgem-env image:
#   bash 3dem-benchmarks/01_secret_model/run/petgem/scripts/build_mt_200.sh

set -euo pipefail

CASE=3dem-benchmarks/01_secret_model/run/petgem
python3 utils/preprocess.py -mode im.mt -order 2 -case_dir "${CASE}" \
    -mesh_filename outputs/topo.msh -receiver_filename outputs/receivers_topo.txt \
    -sigma_file configs/sigmas_start_200.txt -mt_frequency_filename outputs/frequencies.txt \
    -observed_filename outputs/observed_mt.h5 \
    -input_filename outputs/_input_mt_topo_200.h5 -params_filename outputs/_pp_mt_topo_200.txt \
    > "${CASE}/outputs/_pp_mt_topo_200.log"
python3 "${CASE}/scripts/select_frequencies.py" "${CASE}/outputs/_input_mt_topo_200.h5" \
    "${CASE}/outputs/input_mt_topo_256hz_rho200.h5" 256
rm "${CASE}/outputs/_input_mt_topo_200.h5"
