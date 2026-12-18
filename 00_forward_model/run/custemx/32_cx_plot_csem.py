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
csem = read_csem(path + '17_12_2026_Et_p2_direct_Rx01_Tx02.dat')
csem = AttrDict(**csem)
csem2 = read_csem(path + '17_12_2026_Es_p2_direct_Rx01_Tx02.dat')
csem2 = AttrDict(**csem2)


# plot line data
ci = np.array([0, 1, 3, 4, 5])
_, ax = init_fig_ax(csem.cmp[ci], figsize=(20, 12))

for fi in range(len(csem.f)):
    plot_line(csem.rx, csem.data, csem.cmp[ci], ax=ax,
              fi=fi, freq=csem.f[fi], marker='o', markersize=1, tag='Etp2')

for fi in range(len(csem.f)):
    plot_line(csem.rx, csem2.data, csem.cmp[ci], ax=ax,
              fi=fi, freq=csem.f[fi], linestyle='--', color='k', tag='Esp2')

plt.savefig('EH_resp_EtEs_p2_profile.png', bbox_inches='tight')

# plot line misfit
_, ax = init_fig_ax(csem.cmp[ci], figsize=(20, 12))

for fi in range(len(csem.f)):
    plot_line_misfit(csem.rx, csem.data, csem2.data, csem.cmp[ci],
                     ax=ax, lim=100.,
              fi=fi, freq=csem.f[fi], linestyle=':', linewidth=0.5,
              tag='Misfit Et-Es', scale='symlog')

plt.savefig('EH_misf_EtEs_p2_profile.png', bbox_inches='tight')