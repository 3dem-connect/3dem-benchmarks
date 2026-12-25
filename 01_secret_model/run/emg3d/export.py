"""Write the result files: python export.py <name> <label>.

Writes to inversion_results/emg3d: the model as <label>.vts (draped on the
topography, z = elevation) and <label>.png, and the responses of all stations
at the inverted frequencies as emdata, in the format of the data files.
"""
import ast
import sys
import zipfile

import numpy as np
import pyvista as pv

import secret_model as sm
from plot import figure
from topography import read_dem

DEST = sm.HERE.parent.parent/"inversion_results"/"emg3d"


def write_vts(path, grid, res, dem):
    """Subsurface cells, draped on the topography."""
    x, y, z = np.meshgrid(grid.nodes_x, grid.nodes_y, grid.nodes_z[:-1],
                          indexing="ij")
    mesh = pv.StructuredGrid(x, y, z + dem(x, y))
    mesh.cell_data["rho"] = res[:, :, :-1].ravel("F")
    mesh.save(path)


def write_emdata(path, freqs, pred):
    """`pred`: source, receiver (component by component), frequency."""
    with zipfile.ZipFile(sm.DATA/"csem_noisy_v1.zip") as z:
        name = next(n for n in z.namelist()
                    if n.endswith(".emdata") and "__MACOSX" not in n)
        lines = z.read(name).decode().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("# Data"))
    f = sm.read_emdata()[0]
    column = {int(np.argmin(abs(f - q))) + 1: k for k, q in enumerate(freqs)}
    types = {}
    for k, ((re, im), factor, _, _) in enumerate(sm.COMPONENTS.values()):
        v = pred[:, k*451:(k+1)*451]/factor
        types[re], types[im] = v.real, v.imag
    rows = []
    for line in lines[i+2:]:
        if line.strip():
            t, q, s, r, _, err = line.split()
            if int(q) in column:
                v = types[int(t)][int(s)-1, int(r)-1, column[int(q)]]
                rows.append(f"{t:>5}{q:>7}{s:>6}{r:>7} {v:15.8e} {err}")
    head = lines[:i] + [f"# Data:{len(rows):9d}", lines[i+1]]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(path.stem.replace("_responses", "") + ".emdata",
                   "\n".join(head + rows) + "\n")


def rms(name, freqs, **kwargs):
    """RMS (component, frequency) of an emdata file for the masked data."""
    survey = sm.create_survey(freqs, every=1, **kwargs)
    f, _, data = sm.read_emdata(name)
    k = [int(np.argmin(abs(f - q))) for q in freqs]
    pred = np.concatenate([d[:, :, k] for d, _ in data.values()], axis=1)
    r = abs((pred - survey.data.observed.data)
            / survey.standard_deviation.data)**2/2
    comp = sm.components(survey)
    return np.sqrt(np.nanmean(r)), {
        c: np.sqrt(np.nanmean(r[:, comp == c], axis=(0, 1)))
        for c in sm.COMPONENTS}


def main(name, label, workers=6):
    sm.persistent_pool(workers)
    sm.MemoryGuard()
    DEST.mkdir(parents=True, exist_ok=True)
    f = np.load(sm.OUT/f"{name}.npz")
    args = ast.literal_eval(str(f["args"]))
    grid = sm.model_grid(args["width"])
    write_vts(DEST/f"{label}.vts", grid, f["res"], read_dem())
    figure(grid, f["res"]).savefig(DEST/f"{label}.png", dpi=90)

    survey = sm.create_survey(args["freqs"], every=1)
    sim = sm.create_simulation(survey, grid, f["res"], workers)
    sim.compute()
    path = DEST/f"{label}_responses.zip"
    write_emdata(path, args["freqs"], sim.data.synthetic.data)

    total, table = rms(path, args["freqs"], floor_e=0, floor_b=0)
    print(f"RMS with the errors of the data files: {total:.2f}; " + "; ".join(
        f"{c} " + "/".join(f"{v:.2f}" for v in r) for c, r in table.items()))


if __name__ == "__main__":
    main(*sys.argv[1:3])
