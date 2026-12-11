# PETGEM

Forward responses computed with [PETGEM](https://github.com/ocastilloreyes/petgem) 2.2.0,
second-order edge elements (p2) and MUMPS.

| Directory    | Method | Results               |
|--------------|--------|-----------------------|
| `fm_csem/`   | CSEM   | `csem_results/petgem` |
| `fm_mt/`     | AMT    | `amt_results/petgem`  |
| `fm_tdcsem/` | TEM    | `tem_results/petgem`  |

`shared/` contains the mesh geometry and common scripts.

## Setup

- Mesh: 533,099 tetrahedra (CSEM, TEM) and 489,763 (AMT).
- Receivers at z = -0.1 m.
- Result files use the custemx convention: z up, exp(+iωt).
- TEM: step-on, BDF2 time stepping.

## Cost (MareNostrum 5)

- CSEM: 3,361,750 DOFs, 896 CPUs, 2.3-2.5 min per frequency (2 transmitters).
- AMT: 3,107,578 DOFs, 896 CPUs, 3.5-3.8 min per frequency (2 polarizations).
- TEM: 3,361,750 DOFs, 1,120 CPUs, 44 min (2 transmitters, 1,084 time steps).

## Run

Clone this repository into the PETGEM root directory, build PETGEM, and set
`<ACCOUNT>` and `<QUEUE>` in `scripts/run_fm.slurm`. Example for CSEM
(same for `fm_mt` and `fm_tdcsem`):

```bash
# Mesh and input files
bash 3dem-benchmarks/00_forward_model/run/petgem/fm_csem/scripts/build_bundles.sh

# Simulations
cd 3dem-benchmarks/00_forward_model/run/petgem/fm_csem
bash scripts/submit.sh check   # CSEM only
bash scripts/submit.sh 1d
bash scripts/submit.sh 3d

# Validation
python3 scripts/postprocess.py
```

When the validation of the three methods has passed, write the result files:

```bash
python3 ../shared/scripts/write_results.py
```

## Validation

The p2 responses of the layered model (no plate or cylinder) were checked
against empymod (CSEM, TEM) and the analytic impedance (AMT).
