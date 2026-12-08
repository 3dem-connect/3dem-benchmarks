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
from writers_responses import write_csem


# %%  write CSEM E and H-field repsonses

options = ['AirHSEt_p1_direct', 'AirHSEt_p2_direct']
for option in options:
    mod = Results(option)
    for ipatch in range(mod.mp.nrx):
        for itx in range(mod.mp.ntx):
            patch_data = [mod.tf[jf][ipatch][itx] for jf in range(mod.mp.nf)]
            filename = f"21_11_2026_{option}_Rx{ipatch+1:02d}_Tx{itx+1:02d}.dat"
            write_csem(
                "../../csem_results/custemx/" + filename,
                patch_data,
                mod.mp.frequencies,
                mod.mp.rx[ipatch],
                tx_id=itx+1)
