#!/usr/bin/env bash

# ============================================================================
# 3D-EM forward benchmark (TEM): mesh and input bundles
#
# This script meshes geometry/mesh.geo with gmsh and calls utils/preprocess.py
# once per model. The bundles do not depend on the order
# (run_fm.slurm sets -order).
#
# Usage (from the repository root):
#   bash 3dem-benchmarks/00_forward_model/run/petgem/fm_tdcsem/scripts/build_bundles.sh [stage ...]
#
#   mesh  outputs/mesh.msh
#   3d    outputs/input_3d.h5   benchmark model
#   1d    outputs/input_1d.h5   layered model (survey/sigmas_1d.txt)
#   Without a stage: mesh 3d 1d.
#
#   With the petgem-env image:
#   docker run --rm -u $(id -u):$(id -g) -v "$PWD":/workspace -w /workspace \
#       petgem-env:latest bash 3dem-benchmarks/00_forward_model/run/petgem/fm_tdcsem/scripts/build_bundles.sh
#
# Required input:
#   geometry/mesh.geo, ../shared/geometry/{benchmark,survey_data}.geo
#   survey/receivers.txt, survey/sources.txt, survey/waveform.txt
#   survey/sigmas.txt, survey/sigmas_1d.txt
#
# Next step:
#   bash scripts/submit.sh <stage>   (from the fm_tdcsem directory)
#
# Notes:
#   - Requires gmsh, numpy, meshio, h5py and petsc4py (all in petgem-env).
#   - Run shared/scripts/make_survey.py first if the survey files are missing.
# ============================================================================

set -euo pipefail

CASE_DIR=3dem-benchmarks/00_forward_model/run/petgem/fm_tdcsem
STAGES="${*:-mesh 3d 1d}"

mkdir -p "${CASE_DIR}/outputs"

echo "============================================================"
echo "Building the 3D-EM benchmark TEM bundles"
echo "============================================================"
echo "Case directory : ${CASE_DIR}"
echo "Stages         : ${STAGES}"
echo

bundle() {
    local tag="$1" sigmas="$2"
    python3 utils/preprocess.py -mode fm.tdcsem -order 2 -case_dir "${CASE_DIR}" \
        -mesh_filename     outputs/mesh.msh \
        -source_filename   survey/sources.txt \
        -tdcsem_waveform_filename survey/waveform.txt \
        -tdcsem_t_end      1.0 \
        -receiver_filename survey/receivers.txt \
        -sigma_file        "${sigmas}" \
        -input_filename    "outputs/input_${tag}.h5" \
        -params_filename   "outputs/_pp_${tag}.txt"
}

for STAGE in ${STAGES}; do
    case "${STAGE}" in
      mesh) gmsh -3 -nt 4 "${CASE_DIR}/geometry/mesh.geo" -o "${CASE_DIR}/outputs/mesh.msh" ;;
      3d)   bundle 3d survey/sigmas.txt ;;
      1d)   bundle 1d survey/sigmas_1d.txt ;;
      *)    echo "ERROR: unknown stage ${STAGE} (expected: mesh 3d 1d)" >&2; exit 1 ;;
    esac
done

echo
echo "Bundles ready in ${CASE_DIR}/outputs"
