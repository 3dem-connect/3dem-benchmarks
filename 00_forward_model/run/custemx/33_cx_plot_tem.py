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



path = '../../tem_results/custemx/'
tem = read_tem(path + '21_11_2026_RA_p1_direct_Rx01_Tx02.dat')
tem = AttrDict(**tem)
tem2 = read_tem(path + '21_11_2026_RA_p2_direct_Rx01_Tx02.dat')
tem2 = AttrDict(**tem2)

tem = read_tem(path + '22_12_2026_IE_p2_direct_Rx01_Tx02.dat')
tem = AttrDict(**tem)
tem2 = read_tem(path + '22_12_2026_RA_p2_direct_Rx01_Tx02.dat')
tem2 = AttrDict(**tem2)

# tem3 = read_tem('../../tem_results/2026_12_18_RBA_jTEM_p1_TX02.dat')
# tem3 = AttrDict(**tem3)

# tem3.cmp = tem2.cmp

# tem3.data = np.concatenate([
#     np.full_like(tem3.data, 0., dtype=float), tem3.data], axis=2)

tem3 = read_tem('../../tem_results/petgem/28_11_2026_BDF2_p2_direct_Rx01_Tx02.dat')
tem3 = AttrDict(**tem3)

# plot line data
ci = np.array([0, 1, 2, 3, 4, 5])
#ci2 = np.array([0, 1, 2, 5, 4, 3])
ci2=ci
_, ax = init_fig_ax(tem.cmp[ci], figsize=(20, 12), fd=False)

for ti in range(len(tem.t)):
    plot_line_td(tem.rx, tem.data, tem.cmp[ci], ax=ax,
                 ti=ti, time=tem.t[ti], marker='o', markersize=1, tag='IE p2')

for ti in range(len(tem2.t)):
    plot_line_td(tem2.rx, tem2.data, tem2.cmp[ci], ax=ax,
                 ti=ti, time=tem2.t[ti], linestyle='--', linewidth=0.5, 
                 color='0.5', tag='RA p2')
   
# for ti in range(len(tem.t)):
#     plot_line_td(tem3.rx, tem3.data, tem3.cmp[ci2], ax=ax, linewidth=0., 
#                  ti=ti, time=tem3.t[ti], marker='x', tag='Petgem p1')
  
   
# for ti in range(len(tem.t)):
#     plot_line_td(tem3.rx[76:94], tem3.data[:, 76:94], tem3.cmp[ci2], ax=ax,
#                  ti=ti, time=tem3.t[ti], marker='x', tag='RuB p1')

  
#plt.savefig('EdB_resp_p1p2_profile.png', bbox_inches='tight')

# plot tem data misfits
fig, ax = init_fig_ax(tem.cmp, figsize=(20, 12), fd=False)

for ti in range(len(tem.t)):
    plot_line_misfit_td(
        tem2.rx, tem2.data, tem3.data, tem.cmp,
        ax=ax, ti=ti, time=tem.t[ti],
        tag='Misfit', lim=100)

#plt.savefig('EdB_misf_p1p2_profile.png', bbox_inches='tight')


