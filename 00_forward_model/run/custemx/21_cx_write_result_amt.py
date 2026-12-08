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
from writers_responses import write_amt


# %%  write AMT Impedance Z and Tipper T responses

options = ['MT_p1_direct', 'MT_p2_direct']
for option in options:
    mod = Results(option)
    for ipatch in range(mod.mp.nrx):
        patch_data = [mod.tf[jf][ipatch] for jf in range(mod.mp.nf)]
        filename = f"21_11_2026_{option}_Rx{ipatch+1:02d}.dat"
        write_amt(
            "../../amt_results/custemx/" + filename,
            patch_data,
            mod.mp.frequencies,
            mod.mp.rx[ipatch])
