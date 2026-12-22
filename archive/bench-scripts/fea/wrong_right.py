# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""The old plastic-counting squash score and the stress solve on the SAME slices, both against plain cubic infill of
the same weight (100 = no better than turning the infill up).
Usage: python wrong_right.py league.json gcode_folder out.json"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bench  # noqa: E402
import bench_cube  # noqa: E402
from league_table import table  # noqa: E402

res = json.load(open(sys.argv[1]))
new = table(res)
sq, wt = {}, {}
for n in new:
    vol, _ = bench.deposit(os.path.join(sys.argv[2], n + ".gcode"), 1.75, None, 30.0)
    sq[n], wt[n] = bench_cube.squash(vol), res[n]["weight_g"]
c = ["cubic%d" % d for d in (10, 15, 20, 25, 30, 40)]
out = {}
for n in new:
    out[n] = {"title": new[n]["title"], "old": round(100 * sq[n] / float(np.interp(wt[n], [wt[k] for k in c], [sq[k] for k in c])), 1),
              "new_top": new[n]["strong_z_sw"], "new_side": new[n]["strong_x_sw"], "new_rack": new[n]["strong_shear_sw"]}
    print(n, out[n])
json.dump(out, open(sys.argv[3], "w"), indent=1)
