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
import custemx as cx
from custemx.plot import Results
from custemx.plot import plot_line

import sys
sys.path.insert(0, '../../utils')
from writers_responses import write_amt, write_csem, write_tem


# %%  write CSEM E and H-field repsonses

# options = ['AirHSEt_p1_direct', 'AirHSEt_p2_direct']
# for option in options:
#     mod = Results(option)
#     for ipatch in range(mod.mp.nrx):
#         for itx in range(mod.mp.ntx):
#             patch_data = [mod.tf[jf][ipatch][itx] for jf in range(mod.mp.nf)]
#             filename = f"21_11_2026_{option}_Rx{ipatch+1:02d}_Tx{itx+1:02d}.dat"
#             write_csem(
#                 "../../csem_results/custemx/" + filename,
#                 patch_data,
#                 mod.mp.frequencies,
#                 mod.mp.rx[ipatch],
#                 tx_id=itx+1)


# # %%  write AMT Impedance Z and Tipper T responses

# options = ['MT_p1_direct', 'MT_p2_direct']
# for option in options:
#     mod = Results(option)
#     for ipatch in range(mod.mp.nrx):
#         patch_data = [mod.tf[jf][ipatch] for jf in range(mod.mp.nf)]
#         filename = f"21_11_2026_{option}_Rx{ipatch+1:02d}.dat"
#         write_amt(
#             "../../amt_results/custemx/" + filename,
#             patch_data,
#             mod.mp.frequencies,
#             mod.mp.rx[ipatch])


# %%  write AMT Impedance Z and Tipper T responses


# mod = Results('Et_p2_direct')
# options = ['RA_p1_direct', 'RA_p2_direct']

# for option in options:
#     for ipat in range(2):
#         datae = np.load('fwd/' + option + f'/em_data_e_{ipat}.npz')
#         datam = np.load('fwd/' + option + f'/em_data_dbdt_{ipat}.npz')
#         data = np.concatenate((datae['field_vals'], datam['field_vals']),
#                               axis=-1)
#         for itx in range(2):
#             patch_data = data[itx]
#             filename = f"21_11_2026_{option}_Rx{ipat+1:02d}_Tx{itx+1:02d}.dat"
#             write_tem(
#                 "../../tem_results/custemx/" + filename,
#                 patch_data,
#                 datae['time'],
#                 mod.mp.rx[ipat])


# # # %%
# # ax = plot_line(mod.mp.rx[0], mod.tf[1][0][0, :, 3:], label='tf', figsize=[24, 24])


# mod2 = Results('Es_p1_direct')
# ax = plot_line(mod2.mp.rx[0], mod2.tf[0][0][0, :, 3:], label='tf', ax=ax)
# #ax = plot_line(mod2.mp.rx[0], mod2.pf[0][0, :, :3], label='pf', ax=ax)
# #ax = plot_line(mod2.mp.rx[0], mod2.sf[0][0, :, :3], label='sf', ax=ax)


# %%
from custemx.plot import init_fig_ax, plot_line, plot_line_misfit
from custemx.plot import plot_line_td, plot_line_misfit_td
from custemx.plot import plot_slice, plot_slice_quiver, plot_slice_quiver_misfit
# options = ['Et_p1_direct', 'Et_p2_iterative', 'Es_p2_iterative',
#            'Es_p2_direct']
# options = ['Es_p1_direct', 'Et_p1_direct', 'Et_p2_direct', 'Et_p1_iterative',
#            'Et_p2_iterative']
options = ['AirHSEs_p2_direct', 'Test0n12v3iIter_p2_iterative', 'Test0n12v3iIter_p3_iterative']
options = ['flipinitRandom_p2_iterative', 'Random_p2_iterative']

options = ['Et_p1_direct_procn4', 'Es_p1_direct', #'Et_p2_direct', 'Es_p1_direct', 'Es_p2_direct',
           'Et_p1_iterative_procn4', 'Es_p1_iterative']

# options = ['Et_p1_direct_stretched', 'Es_p1_direct_procn4', #'Et_p2_direct', 'Es_p1_direct', 'Es_p2_direct',
#            'Et_p2_direct_stretched', 'Es_p1_direct_stretched']


options = ['Et_p2_direct_stretched', 'Et_p1_direct_stretched',
           'Et_p1_direct_procn4', 'Es_p1_iterative_stretched',
           'Es_p2_iterative_stretched']
            
           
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

mod0 = Results(options[4])
for option in options[:4]:
    mod = Results(option)
    ax = plot_line_misfit(mod.mp.rx[ri], mod.tf[nf][ri][ti], 
                          mod0.tf[nf][ri][ti], cmp=ci,
                          tag=option, ax=ax, markersize=2)
