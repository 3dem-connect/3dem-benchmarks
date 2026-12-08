# -*- coding: utf-8 -*-
"""
Created on Tue Nov  7 12:21:17 2017

@author: Rochlitz.R
"""


import numpy as np
import matplotlib.pyplot as plt

import sys
sys.path.insert(0, '../../utils')
from readers_responses import read_amt, read_csem, read_tem
from plotting import init_fig_ax, plot_line, plot_line_misfit
from plotting import plot_line_td, plot_line_misfit_td
from plotting import plot_slice, plot_slice_quiver, plot_slice_quiver_misfit


class AttrDict(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__
    __delattr__ = dict.__delitem__



path = '../../csem_results/custemx/'
tem = read_csem(path + '21_11_2026_AirHSEt_p1_direct_Rx01_Tx01.dat')
tem = AttrDict(**tem)
tem2 = read_csem(path + '21_11_2026_AirHSEs_p1_direct_Rx01_Tx01.dat')
tem2 = AttrDict(**tem2)

# plot line data
ci = np.array([0, 1, 2, 3, 4, 5])
_, ax = init_fig_ax(tem.cmp[ci], figsize=(20, 12), fd=True)

for ti in range(len(tem.f)):
    plot_line(tem.rx, tem.data, tem.cmp[ci], ax=ax,
              fi=ti, freq=tem.f[ti], marker='o', markersize=1, tag='Etp2')

for ti in range(len(tem.f)):
    plot_line(tem.rx, tem2.data, tem.cmp[ci], ax=ax,
              fi=ti, freq=tem.f[ti], linestyle='--', linewidth=0.5, color='0.5', tag='Esp2')

#plt.savefig('EdB_resp_p1p2_profile.png', bbox_inches='tight')

# plot tem data misfits
fig, ax = init_fig_ax(tem.cmp, figsize=(20, 12), fd=True)

for ti in range(len(tem.f)):
    plot_line_misfit(
        tem.rx, tem.data, tem2.data, tem.cmp,
        ax=ax, fi=ti, freq=tem.f[ti],
        tag='Misfit', lim=100)

#plt.savefig('EdB_misf_p1p2_profile.png', bbox_inches='tight')
asd

path = '../../csem_results/custemx/'
csem = read_csem(path + '21_11_2026_Et_p2_direct_Rx01_Tx02.dat')
csem = AttrDict(**csem)
csem2 = read_csem(path + '21_11_2026_Es_p2_direct_Rx01_Tx02.dat')
csem2 = AttrDict(**csem2)


# # plot line data
# ci = np.array([0, 1, 3, 4, 5])
# _, ax = init_fig_ax(csem.cmp[ci], figsize=(20, 12))



# # plot line data
# ci = np.array([0, 1, 3, 4, 5])
# _, ax = init_fig_ax(csem.cmp[ci], figsize=(20, 12))

# for fi in range(len(csem.f)):
#     plot_line(csem.rx, csem.data, csem.cmp[ci], ax=ax,
#               fi=fi, freq=csem.f[fi], marker='o', markersize=1, tag='Etp2')

# for fi in range(len(csem.f)):
#     plot_line(csem.rx, csem2.data, csem.cmp[ci], ax=ax,
#               fi=fi, freq=csem.f[fi], linestyle='--', color='k', tag='Esp2')

# plt.savefig('EH_resp_EtEs_profile.png', bbox_inches='tight')

# # plot line misfit
# _, ax = init_fig_ax(csem.cmp[ci], figsize=(20, 12))

# for fi in range(len(csem.f)):
#     plot_line_misfit(csem.rx, csem.data, csem2.data, csem.cmp[ci],
#                      ax=ax, lim=100.,
#               fi=fi, freq=csem.f[fi], linestyle=':', linewidth=0.5,
#               tag='Misfit Et-Es', scale='symlog')

# plt.savefig('EH_misf_EtEs_profile.png', bbox_inches='tight')
# asd
# # plot slice data
# ci=[3, 4, 5]
# csem = read_csem(path + '21_11_2026_Et_p2_direct_Rx02_Tx01.dat')
# csem = AttrDict(**csem)
# csem2 = read_csem(path + '21_11_2026_Es_p2_direct_Rx02_Tx01.dat')
# csem2 = AttrDict(**csem2)

# # _, ax = init_fig_ax(csem.cmp[ci], figsize=(20, 12))

# # for fi in range(len(csem.f[:1])):
# #     ax, cbar = plot_slice(csem.rx, csem.data, csem.cmp[ci], ax=ax,
# #                           fi=fi, freq=csem.f[fi], scale='symlog',
# #                           clim=[1e-8, 1e-3])

# # plot vector fields
# _, ax = plt.subplots(2, 2, figsize=(16, 12), sharex=True, sharey=True)

# for fi in range(len(csem.f[1:2])):
#     plot_slice_quiver(csem.rx, csem.data, ax=ax, fi=fi,
#                      freq=csem.f[fi], vlength=100., tag='Es')

# _, ax = plt.subplots(2, 2, figsize=(16, 12), sharex=True, sharey=True)
# for fi in range(len(csem.f[3:4])):
#     plot_slice_quiver_misfit(csem.rx, csem.data, csem2.data, ax=ax, fi=fi,
#                      freq=csem.f[fi], vlength=100., tag='Es', clim=[1e-1, 1e2])

# %%
path = '../../amt_results/custemx/'
amt = read_amt(path + '21_11_2026_MT_p1_direct_Rx01.dat')
amt = AttrDict(**amt)
amt2 = read_amt(path + '21_11_2026_MT_p2_direct_Rx01.dat')
amt2 = AttrDict(**amt2)


# plot line data
ci = np.array([0, 2, 1, 3, 4, 5])
_, ax = init_fig_ax(amt.cmp[ci], figsize=(20, 12))

for fi in range(len(amt.f)):
    plot_line(amt.rx, amt.data, amt.cmp[ci], ax=ax,
              fi=fi, freq=amt.f[fi], marker='o', markersize=1, tag='Etp1')

for fi in range(len(amt.f)):
    plot_line(amt.rx, amt2.data, amt.cmp[ci], ax=ax,
              fi=fi, freq=amt.f[fi], linestyle='--', color='k', tag='Etp2')

plt.savefig('ZT_resp_p1p2_profile.png', bbox_inches='tight')

# plot line misfit
_, ax = init_fig_ax(amt.cmp[ci], figsize=(20, 12))

for fi in range(len(amt.f)):
    plot_line_misfit(amt.rx, amt.data, amt2.data, amt.cmp[ci],
                     ax=ax, lim=100.,
              fi=fi, freq=amt.f[fi], linestyle=':', linewidth=0.5,
              tag='Misfit Et-Es', scale='symlog')


plt.savefig('ZT_misf_p1p2_profile.png', bbox_inches='tight')