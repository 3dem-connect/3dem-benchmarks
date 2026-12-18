#!/usr/bin/env bash
# im.mt or im.csem run. Submit from 01_secret_model/run/petgem:
#   sbatch -N <nodes> scripts/run_im.slurm <mt|csem> <flat|topo> <run> [PETSc options]
# Account and queue: sbatch options or SBATCH_ACCOUNT and SBATCH_QOS.

#SBATCH --job-name=secret
#SBATCH --output=outputs/%x_%j.out
#SBATCH --error=outputs/%x_%j.err
#SBATCH --ntasks-per-node=56
#SBATCH --cpus-per-task=2
#SBATCH --time=02:00:00

set -euo pipefail

KIND="${1:?usage: run_im.slurm <mt|csem> <flat|topo> <run> [options]}"
MODEL="${2:?}"
RUN="${3:?}"
shift 3

ROOT_DIR=../../../..
OUT="outputs/${RUN}_${KIND}_${MODEL}"
INPUT="outputs/input_${KIND}_${MODEL}.h5"
if [[ ! -x "${ROOT_DIR}/build/im.${KIND}" || ! -f "${INPUT}" ]]; then
    echo "ERROR: ${ROOT_DIR}/build/im.${KIND} or ${INPUT} not found"
    exit 1
fi
mkdir -p "${OUT}"
source "${PETGEM_ENV:-${ROOT_DIR}/scripts/mn5/set_env.sh}"

srun --hint=nomultithread -c "${SLURM_CPUS_PER_TASK:-2}" "${ROOT_DIR}/build/im.${KIND}" \
    -options_file "configs/params_${KIND}.txt" -options_file configs/solver_mumps.txt \
    -input_filename "${INPUT}" -output_dir "${OUT}/" -output_filename responses "$@" \
    -log_view ":${OUT}/log_view.txt" > "${OUT}/im.out" 2>&1
