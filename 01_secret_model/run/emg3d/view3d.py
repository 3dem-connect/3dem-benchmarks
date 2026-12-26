"""Interactive 3D view of one or several models, with a switch between them."""
import numpy as np
import plotly.graph_objects as go
import pyvista as pv

import secret_model as sm
from topography import read_dem

RESISTIVE, CONDUCTIVE = 400, 35  # Ohm m
MAX_DEPTH = 1000                 # Low sensitivity below
HALF = 2400                      # Survey area (m)


def body(mesh, value, above, **kwargs):
    """Surface of the part of the model above (or below) a resistivity."""
    dims = mesh.dimensions
    x, y, z = (mesh.points[:, i].reshape(dims, order="F") for i in range(3))
    depth = z[0, 0, -1] - z[0, 0]
    lim = []
    for inside in (abs(x[:, 0, 0]) <= HALF + 1, abs(y[0, :, 0]) <= HALF + 1,
                   depth <= MAX_DEPTH + 1):
        i = np.flatnonzero(inside)
        lim += [i[0], i[-1]]
    box = mesh.extract_subset(lim)
    box.cell_data["log"] = np.log10(box.cell_data["rho"])
    box = box.cell_data_to_point_data()
    part = box.clip_scalar(scalars="log", value=float(np.log10(value)),
                           invert=not above)
    surf = part.extract_surface(algorithm="dataset_surface").triangulate()
    # Same orientation of all triangles, for a smooth shading
    surf = surf.compute_normals(cell_normals=False, split_vertices=False,
                                consistent_normals=True,
                                auto_orient_normals=True)
    # Whole meters and 32 bit keep the notebook small
    p = np.round(surf.points).astype("float32")
    i, j, k = surf.faces.reshape(-1, 4)[:, 1:].T.astype("int32")
    return go.Mesh3d(x=p[:, 0], y=p[:, 1], z=p[:, 2], i=i, j=j, k=k,
                     hoverinfo="skip", showlegend=True, **kwargs)


def view(models):
    """Plotly figure; `models`: {label: draped mesh}, the first is shown."""
    dem = read_dem()
    fig = go.Figure()
    for n, mesh in enumerate(models.values()):
        opts = {"visible": n == 0}
        fig.add_trace(body(mesh, RESISTIVE, True, color="firebrick",
                           name=f"> {RESISTIVE} Ωm", **opts))
        fig.add_trace(body(mesh, CONDUCTIVE, False, color="steelblue",
                           opacity=0.5, name=f"< {CONDUCTIVE} Ωm", **opts))

    # Surface, transmitters, receivers
    g = np.linspace(-HALF, HALF, 49)
    x, y = np.meshgrid(g, g)
    fig.add_trace(go.Surface(
        x=g, y=g, z=np.round(dem(x, y)).astype("float32"), opacity=0.2,
        colorscale=[[0, "tan"], [1, "tan"]], showscale=False,
        hoverinfo="skip", name="Surface", showlegend=True))
    line = []
    for w in sm.read_wires():
        t = np.linspace(0, 1, 61)
        wx, wy = w[0] + t*(w[1] - w[0]), w[2] + t*(w[3] - w[2])
        line += [np.c_[wx, wy, dem(wx, wy) + 8], np.full((1, 3), np.nan)]
    line = np.concatenate(line)
    fig.add_trace(go.Scatter3d(
        x=line[:, 0], y=line[:, 1], z=line[:, 2], mode="lines",
        line={"color": "black", "width": 5}, hoverinfo="skip",
        name="Transmitters"))
    xy = sm.read_emdata()[1]
    fig.add_trace(go.Scatter3d(
        x=xy[:, 0], y=xy[:, 1], z=dem(*xy.T) + 8, mode="markers",
        marker={"color": "gray", "size": 1.5}, hoverinfo="skip",
        name="Receivers"))

    # The switch: two traces per model, then the three common ones
    buttons = [
        {"label": label, "method": "restyle", "args": [
            {"visible": [k == n for k in range(len(models)) for _ in "rc"]},
            list(range(2*len(models)))]}
        for n, label in enumerate(models)]
    fig.update_layout(
        updatemenus=[{"type": "buttons", "direction": "right", "x": 0,
                      "xanchor": "left", "y": 1.0, "yanchor": "bottom",
                      "buttons": buttons}],
        height=650, margin={"l": 0, "r": 0, "t": 50, "b": 0},
        uirevision="keep",  # Keep the camera when switching
        legend={"itemsizing": "constant", "y": 0.95},
        scene={"xaxis_title": "East (m)", "yaxis_title": "North (m)",
               "zaxis_title": "Elevation (m)", "aspectmode": "data",
               "camera": {"eye": {"x": -0.9, "y": -1.9, "z": 1.0},
                          "center": {"x": 0, "y": 0, "z": -0.15}}})
    return fig
