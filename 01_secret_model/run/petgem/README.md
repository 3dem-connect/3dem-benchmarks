# PETGEM: secret model

MT (`im.mt`) and CSEM (`im.csem`) inversion with [PETGEM](https://github.com/ocastilloreyes/petgem) 2.2.0,
second-order edge elements (p2) and MUMPS.

Results in `inversion_results/petgem`:

| Model              | Data | Start   | Free cells | RMS   |
|--------------------|------|---------|------------|-------|
| `MT_start100`      | MT   | 100 Ω·m | all        | 1.087 |
| `MT_start200`      | MT   | 200 Ω·m | all        | 1.026 |
| `MT_start200_core` | MT   | 200 Ω·m | core box   | 1.061 |
| `CSEM_start100`    | CSEM | 100 Ω·m | all        | 1.072 |

## Setup

- Frequencies: 1, 4, 16, 64, 256 Hz; CSEM also 1024 Hz. All stations; 4 transmitters.
- MT data: impedance and tipper. CSEM data: Ex, Ey, Bx, By, Bz.
- Errors: those of the data files.
- Mesh: 277,625 tetrahedra with topography.
- L-BFGS, regularization λ = 0.1 (`configs/params_inversion.txt`).
- Core box: -4 to 4 km in x and y, -3000 to 1000 m in z (local z = elevation - 600 m).
- Result files: local survey frame (x east, y north), z = elevation (m).
  `.vtu`: subsurface cells, `rho` (Ω·m). `.xyz`: x, y, z, rho on a regular grid
  (50 m in x and y, 25 m in z). `_responses.zip`: predicted data of the final
  model at all stations and the inverted frequencies, in the format, units and
  errors of the data files (edi for MT, emdata for CSEM).

## Cost (MareNostrum 5, 224 CPUs)

- MT_start100: 1,758,818 dofs, 34 iterations, 2 h 22 min.
- MT_start200: 1,758,818 dofs, 80 iterations, 5 h 11 min.
- MT_start200_core: 1,758,818 dofs, 103 iterations, 6 h 49 min.
- CSEM_start100: 1,751,278 dofs, 15 iterations, 1 h 32 min.

## Run

Clone this repository into the PETGEM root directory, build PETGEM, and set
`SBATCH_ACCOUNT` and `SBATCH_QOS`.

```bash
# Data, meshes and input files, from the PETGEM root
bash 3dem-benchmarks/01_secret_model/run/petgem/scripts/build_bundles.sh
bash 3dem-benchmarks/01_secret_model/run/petgem/scripts/build_mt_200.sh

# Pilot runs, from this directory
bash scripts/submit_pilot.sh
python3 scripts/analyze_pilot.py

# Inversions, from this directory
python3 scripts/select_frequencies.py outputs/input_mt_topo.h5 outputs/input_mt_topo_256hz.h5 256
bash scripts/submit_inversion.sh
bash scripts/submit_mt_200.sh
bash scripts/submit_mt_200_box.sh

# Analysis and result files
python3 scripts/analyze_inversion.py
python3 scripts/write_results.py
```
