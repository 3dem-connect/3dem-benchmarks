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
from custemx.plot import plot_line

import sys
sys.path.insert(0, '../../utils')
from writers_responses import write_tem


# %%  write TEM responses

mod = Results('Et_p2_direct')
options = ['RA_p1_direct_large', 'RA_p2_direct_large']
for option in options:
    for ipat in range(2):
        datae = np.load('fwd/' + option + f'/em_data_e_{ipat}.npz')
        datam = np.load('fwd/' + option + f'/em_data_dbdt_{ipat}.npz')
        data = np.concatenate((datae['field_vals'], datam['field_vals']),
                              axis=-1)
        for itx in range(2):
            patch_data = data[itx]
            filename = f"22_12_2026_{option[:-6]}_Rx{ipat+1:02d}_Tx{itx+1:02d}.dat"
            write_tem(
                "../../tem_results/custemx/" + filename,
                patch_data,
                datae['time'],
                mod.mp.rx[ipat])
