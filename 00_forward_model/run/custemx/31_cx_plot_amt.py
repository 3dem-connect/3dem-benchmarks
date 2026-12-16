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

# %%
path = '../../amt_results/custemx/'
path2 = '../../amt_results/petgem/'
amt = read_amt(path + '21_11_2026_MT_p1_direct_Rx01.dat')
amt = AttrDict(**amt)
amt2 = read_amt(path + '21_11_2026_MT_p2_direct_Rx01.dat')
amt2 = AttrDict(**amt2)


# amt2 = read_amt(path2 + '28_11_2026_MT_p2_direct_Rx01.dat')
# amt2 = AttrDict(**amt2)

# plot line data
ci = np.array([0, 2, 1, 3, 4, 5])
_, ax = init_fig_ax(amt.cmp[ci], figsize=(20, 12))

for fi in range(len(amt.f)):
    plot_line(amt.rx, amt.data, amt.cmp[ci], ax=ax,
              fi=fi, freq=amt.f[fi], marker='o', markersize=1, tag='Etp1')

for fi in range(len(amt.f)):
    plot_line(amt.rx, amt2.data, amt.cmp[ci], ax=ax,
              fi=fi, freq=amt.f[fi], linestyle='--', color='k', tag='Etp2')

#plt.savefig('ZT_resp_p1p2_profile.png', bbox_inches='tight')

# plot line misfit
_, ax = init_fig_ax(amt.cmp[ci], figsize=(20, 12))

for fi in range(len(amt.f)):
    plot_line_misfit(amt.rx, amt.data, amt2.data, amt.cmp[ci],
                     ax=ax, lim=100.,
              fi=fi, freq=amt.f[fi], linestyle=':', linewidth=0.5,
              tag='Misfit p1 p2', scale='symlog')


#plt.savefig('ZT_misf_p1p2_profile.png', bbox_inches='tight')