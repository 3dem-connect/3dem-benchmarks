#!/usr/bin/env bash

# ============================================================================
# 3D-EM forward benchmark (CSEM): mesh and input bundles
#
# This script meshes geometry/mesh.geo with gmsh and calls utils/preprocess.py
# once per frequency and model. The bundles do not depend on the order
# (run_fm.slurm sets -order).
#
# Usage (from the repository root):
#   bash 3dem-benchmarks/00_forward_model/run/petgem/fm_csem/scripts/build_bundles.sh [stage ...]
#
#   mesh  outputs/mesh.msh
#   3d    outputs/input_3d_f<F>.h5   benchmark model, one bundle per frequency
#   1d    outputs/input_1d_f<F>.h5   layered model (survey/sigmas_1d.txt)
#   dip   outputs/input_dip_f1.h5    benchmark model at 1 Hz, every dipole its
#                                    own transmitter (grouping check)
#   Without a stage: mesh 3d 1d dip.
#
#   With the petgem-env image:
#   docker run --rm -u $(id -u):$(id -g) -v "$PWD":/workspace -w /workspace \
#       petgem-env:latest bash 3dem-benchmarks/00_forward_model/run/petgem/fm_csem/scripts/build_bundles.sh
#
# Required input:
#   geometry/mesh.geo, ../shared/geometry/{benchmark,survey_data}.geo
#   survey/receivers.txt, survey/sources_f<F>.txt, survey/sources_dipoles_f1.txt
#   survey/sigmas.txt, survey/sigmas_1d.txt
#
# Next step:
#   bash scripts/submit.sh <stage>   (from the fm_csem directory)
#
# Notes:
#   - Requires gmsh, numpy, meshio, h5py and petsc4py (all in petgem-env).
#   - Run shared/scripts/make_survey.py first if the survey files are missing.
# ============================================================================

set -euo pipefail

CASE_DIR=3dem-benchmarks/00_forward_model/run/petgem/fm_csem
FREQS="1 10 100 1000 10000"
STAGES="${*:-mesh 3d 1d dip}"

mkdir -p "${CASE_DIR}/outputs"

echo "============================================================"
echo "Building the 3D-EM benchmark CSEM bundles"
echo "============================================================"
echo "Case directory : ${CASE_DIR}"
echo "Stages         : ${STAGES}"
echo

bundle() {
    local tag="$1" sources="$2" sigmas="$3"
    python3 utils/preprocess.py -mode fm.csem -order 2 -case_dir "${CASE_DIR}" \
        -mesh_filename     outputs/mesh.msh \
        -source_filename   "${sources}" \
        -receiver_filename survey/receivers.txt \
        -sigma_file        "${sigmas}" \
        -input_filename    "outputs/input_${tag}.h5" \
        -params_filename   "outputs/_pp_${tag}.txt"
}

for STAGE in ${STAGES}; do
    case "${STAGE}" in
      mesh) gmsh -3 -nt 4 "${CASE_DIR}/geometry/mesh.geo" -o "${CASE_DIR}/outputs/mesh.msh" ;;
      3d)   for F in ${FREQS}; do bundle "3d_f${F}" "survey/sources_f${F}.txt" survey/sigmas.txt; done ;;
      1d)   for F in ${FREQS}; do bundle "1d_f${F}" "survey/sources_f${F}.txt" survey/sigmas_1d.txt; done ;;
      dip)  bundle dip_f1 survey/sources_dipoles_f1.txt survey/sigmas.txt ;;
      *)    echo "ERROR: unknown stage ${STAGE} (expected: mesh 3d 1d dip)" >&2; exit 1 ;;
    esac
done

echo
echo "Bundles ready in ${CASE_DIR}/outputs"
