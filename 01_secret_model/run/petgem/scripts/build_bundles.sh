#!/usr/bin/env bash
# Data, meshes and input bundles of the pilot.
# Run from the PETGEM root in the petgem-env image:
#   bash 3dem-benchmarks/01_secret_model/run/petgem/scripts/build_bundles.sh

set -euo pipefail

CASE=3dem-benchmarks/01_secret_model/run/petgem
ORDER="${ORDER:-2}"
mkdir -p "${CASE}/outputs"

python3 "${CASE}/scripts/convert_data.py"
python3 "${CASE}/scripts/make_geometry.py" ${GEOMETRY_ARGS:-}
printf '1\n4\n16\n64\n256\n1024\n' > "${CASE}/outputs/frequencies.txt"

for M in flat topo; do
    python3 "${CASE}/scripts/make_mesh.py" "${M}"
    python3 utils/preprocess.py -mode im.mt -order "${ORDER}" -case_dir "${CASE}" \
        -mesh_filename "outputs/${M}.msh" -receiver_filename "outputs/receivers_${M}.txt" \
        -sigma_file configs/sigmas_start.txt -mt_frequency_filename outputs/frequencies.txt \
        -observed_filename outputs/observed_mt.h5 \
        -input_filename "outputs/input_mt_${M}.h5" -params_filename "outputs/_pp_mt_${M}.txt" \
        > "${CASE}/outputs/_pp_mt_${M}.log"
    python3 utils/preprocess.py -mode im.csem -order "${ORDER}" -case_dir "${CASE}" \
        -mesh_filename "outputs/${M}.msh" -receiver_filename "outputs/receivers_${M}.txt" \
        -sigma_file configs/sigmas_start.txt -im_source_filename "outputs/sources_${M}.txt" \
        -observed_filename outputs/observed_csem.h5 \
        -input_filename "outputs/input_csem_${M}.h5" -params_filename "outputs/_pp_csem_${M}.txt" \
        > "${CASE}/outputs/_pp_csem_${M}.log"
done
ls -la "${CASE}"/outputs/input_*.h5
