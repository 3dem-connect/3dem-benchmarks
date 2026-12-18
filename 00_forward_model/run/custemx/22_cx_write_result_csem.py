#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
@author:  Rochlitz.R / Skibbe.N
"""
# %%
# ########################################################################### #
# # # # #                    Visualization script                     # # # # #
# ########################################################################### #

import numpy as np
from custemx.plot import Results

import sys
sys.path.insert(0, '../../utils')
from writers_responses import write_csem


# %%  write CSEM E and H-field repsonses

options2 = ['Es_p1_direct_procn4', 'Es_p2_direct_procn4',
           'Es_p1_iterative_procn4', 'Es_p2_iterative_procn4']


options = ['Et_p1_direct_procn4', 'Et_p2_direct_procn4',
           'Et_p1_iterative_procn4', 'Et_p2_iterative_procn4']

# for option in options:
#     mod = Results(option)
#     for ipatch in range(mod.mp.nrx):
#         for itx in range(mod.mp.ntx):
#             patch_data = [mod.tf[jf][ipatch][itx] for jf in range(mod.mp.nf)]
#             filename = f"17_12_2026_{option}_Rx{ipatch+1:02d}_Tx{itx+1:02d}.dat"
#             write_csem(
#                 "../../csem_results/custemx/" + filename,
#                 patch_data,
#                 mod.mp.frequencies,
#                 mod.mp.rx[ipatch],
#                 tx_id=itx+1)


# %%
from custemx.plot import init_fig_ax, plot_line, plot_line_misfit


nf = 0
ri= 0
ti = 0
ci = np.array(['Ex', 'Ey', 'Ez'])
#ci = np.array(['Hx', 'Hy', 'Hz'])
mod = Results(options[0])
_, ax = init_fig_ax(ci, figsize=(20, 12), fd=True)


for option in options:
    mod = Results(option)
    ax = plot_line(mod.mp.rx[ri], mod.tf[nf][ri][ti], cmp=ci,
                   tag=option, ax=ax, markersize=2)

_, ax = init_fig_ax(ci, figsize=(20, 12), fd=True)

mod0 = Results(options2[1])
for option in options2 + options:
    mod = Results(option)
    ax = plot_line_misfit(mod.mp.rx[ri], mod.tf[nf][ri][ti], 
                          mod0.tf[nf][ri][ti], cmp=ci,
                          tag=option, ax=ax, markersize=2)