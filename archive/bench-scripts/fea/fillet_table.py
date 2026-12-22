# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Fillet rows of league.json: % of the 15 % cubic control, then against cubic infill of the same weight.
Usage: python fillet_table.py league.json"""
import json
import sys

import numpy as np

r = json.load(open(sys.argv[1]))
C = ("z", "x", "shear", "punch", "twist", "corner")
cu = [r["cubic%d" % d] for d in (10, 15, 20, 25, 30, 40)]
w = [q["weight_g"] for q in cu]
ctl = r["cubic15"]
print("%-44s %4s %4s | %s | same weight" % ("", "wt", "time", " ".join("%6s" % c for c in C)))
for n, i in r.items():
    if "twist" not in i or "punch" not in i and n not in ("walls3",):
        continue
    for key, lab in (("F_yield", "strength"), ("k", "stiffness")):
        a = [100 * i[c][key] / ctl[c][key] if c in i else np.nan for c in C]
        s = [100 * i[c][key] / np.interp(i["weight_g"], w, [q[c][key] for q in cu]) if c in i else np.nan for c in C]
        print("%-34s %-9s %4.0f %4.0f | %s | %s" % (i["title"][:34], lab, 100 * i["weight_g"] / ctl["weight_g"], 100 * i["time_min"] / ctl["time_min"],
              " ".join("%6.0f" % v for v in a), " ".join("%5.0f" % v for v in s)))
