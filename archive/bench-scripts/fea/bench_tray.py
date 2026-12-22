# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Open box (40 x 40 x 30 mm outside, open top, solid plastic, NOT sliced): do inside fillets beat thicker walls?
Control: 1.6 mm walls and floor, sharp inside corners.  Underside held.  Loads: 'push' = the middle of one wall's rim
pushed outwards (8 x 4 mm patch), 'fill' = even outward pressure on all four walls (a box full of something heavy).
Usage: python bench_tray.py out.json [block size, 0.4 or 0.2]"""
import ctypes
import json
import sys

import numpy as np

import fea
from fea import E0, NU, YIELD, P

SX, SY, SZ = 40.0, 40.0, 30.0


def tray(h, t=1.6, R=0.0, where="none"):
    """Solid fraction [z, y, x]; the cavity's edges are rounded by R or its floor corners cut by a gusset."""
    n = [int(round(s / h)) for s in (SX, SY, SZ)]
    c = [(np.arange(k) + .5) * h for k in n]
    x, y, z = np.meshgrid(c[0] - SX / 2, c[1] - SY / 2, c[2], indexing="ij")
    ax, ay = SX / 2 - t - np.abs(x), SY / 2 - t - np.abs(y)       # distance inside the cavity from walls and floor
    az = z - t
    d = np.minimum(np.minimum(ax, ay), az)
    if where in ("upright", "floor", "all"):
        q = [R - ax, R - ay, R - az]
        if where == "upright":
            q[2] = np.zeros_like(x)
        r2 = sum(np.maximum(k, 0) ** 2 for k in q)
        if where == "floor":                                     # only wall-to-floor edges, uprights stay sharp
            e = np.minimum(ax, ay)
            r2 = np.maximum(R - e, 0) ** 2 + np.maximum(R - az, 0) ** 2
        d = np.minimum(d, R - np.sqrt(r2))
    if where == "gusset":
        d = np.minimum(d, (ax + ay + az - R) / np.sqrt(3))
    return np.clip(.5 - d / h, 0, 1).transpose(2, 1, 0).astype(np.float32)


def solve(rho, h, case):
    r = np.pad(np.where(rho < .05, 0, rho), [(0, (-s) % 8) for s in rho.shape]).astype(np.float32)
    nz, ny, nx = r.shape
    lz, ly, lx = rho.shape
    nn = (nz + 1, ny + 1, nx + 1, 3)
    fix, u, f = np.zeros(nn, np.uint8), np.zeros(nn), np.zeros(nn)
    fix[0] = 1
    a, b = int(round(4 / h)), int(round(4 / h))
    if case == "push":
        f[lz - b:lz + 1, ly // 2 - a:ly // 2 + a + 1, lx, 0] = 1
    else:
        k0 = int(round(1.6 / h))
        f[k0:lz + 1, :ly + 1, lx, 0], f[k0:lz + 1, :ly + 1, 0, 0] = 1, -1
        f[k0:lz + 1, ly, :lx + 1, 1], f[k0:lz + 1, 0, :lx + 1, 1] = 1, -1
    F = np.abs(f).sum()
    f *= 100.0 / F                                                # 100 N in all
    E = np.ascontiguousarray(r * E0)
    L = fea.lib()
    L.fe_setup(nx, ny, nz, ctypes.c_double(h), ctypes.c_double(NU), P(E), P(fix))
    res = ctypes.c_double()
    it = L.fe_solve(P(u), P(f), ctypes.c_double(1e-5), 500, ctypes.byref(res))
    vm = np.zeros(r.shape, np.float32)
    L.fe_stress(P(u), ctypes.c_double(E0), P(vm), None)
    L.fe_free()
    m = r > .5
    v, w = vm[m], r[m]
    o = np.argsort(v)
    cw = np.cumsum(w[o]) / w.sum()
    p = {q: float(v[o][np.searchsorted(cw, q)]) for q in (.98, .998)}
    return {"k": 100.0 ** 2 / float((u * f).sum()), "F98": 100 * YIELD / p[.98], "F998": 100 * YIELD / p[.998], "it": it}


V = [("CONTROL: 1.6 mm, sharp corners", dict()), ("2.0 mm walls and floor", dict(t=2.0)), ("2.4 mm walls and floor", dict(t=2.4)),
     ("2.8 mm walls and floor", dict(t=2.8)), ("Upright corners, 3 mm fillet", dict(R=3.0, where="upright")),
     ("Upright corners, 5 mm fillet", dict(R=5.0, where="upright")),
     ("Wall-to-floor edges, 3 mm fillet", dict(R=3.0, where="floor")), ("Wall-to-floor edges, 5 mm fillet", dict(R=5.0, where="floor")),
     ("Every inside edge, 3 mm fillet", dict(R=3.0, where="all")), ("Every inside edge, 5 mm fillet", dict(R=5.0, where="all")),
     ("3-way corner gussets, 8 mm legs", dict(R=8.0, where="gusset")), ("3-way corner gussets, 14 mm legs", dict(R=14.0, where="gusset"))]

if __name__ == "__main__":
    h = float(sys.argv[2]) if len(sys.argv) > 2 else .4
    R = {}
    for name, kw in V:
        if h < .4 and not any(s in name for s in ("CONTROL", "2.0", "2.4", "edges, 3", "edge, 3")):
            continue
        rho = tray(h, **kw)
        R[name] = {"g": round(float(rho.sum()) * h ** 3 * 1.24e-3, 2), **{c: solve(rho, h, c) for c in ("push", "fill")}}
    ctl = R[V[0][0]]
    ref = [R[n] for n, kw in V if n in R and (not kw or "where" not in kw)]
    for name, i in R.items():
        line = "%-34s %5.1f g %4.0f |" % (name, i["g"], 100 * i["g"] / ctl["g"])
        for c in ("push", "fill"):
            for q in ("k", "F98", "F998"):
                i[c]["rel_" + q] = round(100 * i[c][q] / ctl[c][q], 1)
                i[c]["sw_" + q] = round(100 * i[c][q] / float(np.interp(i["g"], [k["g"] for k in ref], [k[c][q] for k in ref])), 1)
                line += " %s %s %4.0f (%4.0f)" % (c, q, i[c]["rel_" + q], i[c]["sw_" + q])
        print(line, i["push"]["it"], flush=True)
    json.dump(R, open(sys.argv[1], "w"), indent=1)
