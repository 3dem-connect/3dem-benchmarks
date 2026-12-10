#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
@author:  Rochlitz.R / Skibbe.N
"""
# %%
# ########################################################################### #
# # # # #        Forward modeling benchmark simulation script         # # # # #
# ########################################################################### #
from custemx.mod import Mod

# specify polynomial order and conductivities (air, subsurface) and frequencies

# Notice: p = 1 or 2, 3 can be tested but is likely too excessive for
# the chosen refinement of the model setup

sig_vals = {0: 1e-8,
            1: 1/500.,
            2: 1/5000.,
            3: 1/10.,
            4: 1/5000.,
            5: 1/4000.}

# specify frequencies
freqs = [1e0, 1e1, 1e2, 1e3, 1e4]

p = 2  # choose 1 or 2, (3 would require other discretization)

for solver in ['direct']: #, 'iterative']:
    mp = {'name': f'MT_p{p}_{solver}',
          'mode': 'MT1D',
          'p': p,
          'frequency': freqs,
          'sig': sig_vals,
          'solver': solver}

    mod = Mod(mesh='meshes/benchmark_mesh_amt_v2.xdmf', mp=mp)
    mod.solve()   # pvd=True to export results on global mesh for Paraview
