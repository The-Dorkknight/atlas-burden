# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Turn league.json into relative scores.  Two yardsticks, both against real slices of the same box:
  % of control      - the 15 % cubic box = 100
  vs same weight    - against plain cubic infill of the SAME weight (straight-line between the 10-40 % slices);
                      100 = no better than just turning the infill up.
Usage: python league_table.py league.json [suffix]"""
import json
import sys

import numpy as np

CASES = ("z", "x", "shear")


def table(res, suf=""):
    curve = [res["cubic%d" % d] for d in (10, 15, 20, 25, 30, 40)]
    w = [c["weight_g"] for c in curve]
    ctl = res["cubic15"]
    out = {}
    for n, i in res.items():
        if "z" not in i:
            continue
        r = {"title": i["title"], "weight": 100 * i["weight_g"] / ctl["weight_g"],
             "time": 100 * i["time_min"] / ctl["time_min"], "weight_g": i["weight_g"]}
        for q, s in (("k", "stiff"), ("F_yield", "strong")):
            a, b = [], []
            for c in CASES:
                v = i[c][q]
                r["%s_%s" % (s, c)] = 100 * v / ctl[c][q]
                m = v / np.interp(i["weight_g"], w, [x[c][q] for x in curve])
                r["%s_%s_sw" % (s, c)] = 100 * m
                a.append(v / ctl[c][q])
                b.append(m)
            r[s] = 100 * float(np.exp(np.mean(np.log(a))))       # all-round = geometric mean of the three loads
            r[s + "_sw"] = 100 * float(np.exp(np.mean(np.log(b))))
        out[n] = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()}
    return out


if __name__ == "__main__":
    t = table(json.load(open(sys.argv[1])))
    print("%-40s %5s %5s | %5s %5s %5s | %5s %5s %5s | SW stiff z x sh all | SW strong z x sh all" % ("", "wt", "time", "Kz", "Kx", "Ksh", "Fz", "Fx", "Fsh"))
    for n, r in sorted(t.items(), key=lambda q: -q[1]["strong_sw"]):
        print("%-40s %5.0f %5.0f | %5.0f %5.0f %5.0f | %5.0f %5.0f %5.0f | %4.0f %4.0f %4.0f %4.0f | %4.0f %4.0f %4.0f %4.0f" % (
            r["title"], r["weight"], r["time"], *[r["stiff_" + c] for c in CASES], *[r["strong_" + c] for c in CASES],
            *[r["stiff_%s_sw" % c] for c in CASES], r["stiff_sw"], *[r["strong_%s_sw" % c] for c in CASES], r["strong_sw"]))
