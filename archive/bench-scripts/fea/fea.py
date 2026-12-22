# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Python side of the voxel solver (voxfe.c): G-code -> beads -> 0.2 mm blocks -> stiffness, yield, buckling."""
import ctypes
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
E0, NU, YIELD = 3000.0, 0.35, 50.0      # typical PLA figures (assumed, not measured); only ratios are reported
_lib = None


def lib():
    global _lib
    if _lib is None:
        so = os.path.join(os.environ.get("TMPDIR", "/tmp"), "voxfe.so")
        src = os.path.join(HERE, "voxfe.c")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC",
                                   "-o", so, src, "-lm"])
        _lib = ctypes.CDLL(so)
        _lib.fe_solve.restype = ctypes.c_int
    return _lib


def P(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def voxelise(gcode, size, layer=0.2, filament=1.75, ss=5):
    """Solid fraction [z, y, x] in 0.2 mm blocks. Bead width = extruded area / layer height (volume is kept)."""
    import run_engine as eng
    mv = [m for m in eng._moves(gcode) if m[7] > 0 and m[0] >= 0]
    a = np.array([(m[0], m[3], m[4], m[5], m[6], m[7]) for m in mv], float)
    kinds = np.array([m[1] for m in mv])
    wall = np.char.startswith(kinds, "WALL-OUTER")
    cx = (a[wall][:, [1, 3]].min() + a[wall][:, [1, 3]].max()) / 2
    cy = (a[wall][:, [2, 4]].min() + a[wall][:, [2, 4]].max()) / 2
    a[:, [1, 3]] += size[0] / 2 - cx
    a[:, [2, 4]] += size[1] / 2 - cy
    ln = np.hypot(a[:, 3] - a[:, 1], a[:, 4] - a[:, 2])
    ok = ln > 1e-3
    a, ln, kinds = a[ok], ln[ok], kinds[ok]
    vol = a[:, 5] * math.pi * filament ** 2 / 4
    w = np.clip(vol / ln / layer, 0.05, 1.2)
    n = [int(round(s / layer)) for s in size]
    o = np.argsort(a[:, 0], kind="stable")
    seg = np.column_stack([a[o, 1:5], w[o]]).astype(np.float32)
    lay = a[o, 0].astype(np.int32)
    out = np.zeros((n[2], n[1], n[0]), np.float32)
    lib().raster(P(seg), P(lay), ctypes.c_long(len(seg)), n[0], n[1], n[2], ctypes.c_double(layer), ss, P(out))
    return out, float(vol.sum())


def analyse(rho, h, case, buckle=0, tol=1e-5, maxit=600):
    """case: 'punch' = a 12 mm square pressed into the middle of the top skin, 'z' squash, 'x' sideways squash, 'shear' racking (top pushed along x, held level).
    Returns stiffness N/mm, load at yield N, buckling load N."""
    n0 = rho.shape
    pad = [(0, (-s) % 8) for s in n0]
    r = np.pad(np.where(rho < 0.05, 0, rho), pad).astype(np.float32)
    nz, ny, nx = r.shape
    E = np.ascontiguousarray(r * E0)
    nn = (nz + 1, ny + 1, nx + 1, 3)
    fix = np.zeros(nn, np.uint8)
    u = np.zeros(nn)
    lz, lx = n0[0], n0[2]
    d = 0.001 * (lx if case == "x" else lz) * h            # 0.1 % strain
    if case == "x":
        fix[:, :, 0, 0] = fix[:, :, lx, 0] = 1
        u[:, :, lx, 0] = -d
        fix[0, 0, 0, 1:] = 1
        fix[0, n0[1], 0, 2] = 1
        face = (slice(None), slice(None), lx, 0)
    elif case == "twist":                                   # top skin turned about the upright axis, held level
        fix[0] = 1
        fix[lz, :n0[1] + 1, :lx + 1] = 1
        yy, xx = np.mgrid[0:n0[1] + 1, 0:lx + 1]
        a = 0.001 * lz / lx * 2                             # rim moves about 0.1 % of the height
        u[lz, :n0[1] + 1, :lx + 1, 0] = -a * (yy - n0[1] / 2) * h
        u[lz, :n0[1] + 1, :lx + 1, 1] = a * (xx - lx / 2) * h
        face = None
    elif case == "corner":                                  # an 8 mm square pressed down on one top corner
        fix[0] = 1
        q = int(round(8.0 / h))
        face = (lz, slice(0, q + 1), slice(0, q + 1), 2)
        fix[face] = 1
        u[face] = -d
    elif case == "punch":
        fix[0] = 1
        q = int(round(6.0 / h))
        cy, cx = n0[1] // 2, lx // 2
        face = (lz, slice(cy - q, cy + q + 1), slice(cx - q, cx + q + 1), 2)
        fix[face] = 1
        u[face] = -d
    else:
        fix[0] = 1
        fix[lz, :n0[1] + 1, :lx + 1] = 1                      # platens grip the skins (rough platens)
        u[lz, :n0[1] + 1, :lx + 1, 2 if case == "z" else 0] = -d if case == "z" else d
        face = (lz, slice(None), slice(None), 2 if case == "z" else 0)
    L = lib()
    L.fe_setup(nx, ny, nz, ctypes.c_double(h), ctypes.c_double(NU), P(E), P(fix))
    res = ctypes.c_double()
    it = L.fe_solve(P(u), None, ctypes.c_double(tol), maxit, ctypes.byref(res))
    f = np.zeros(nn)
    L.fe_force(P(u), P(f))
    if face is None:                                        # torque, N mm
        F, d = abs(float((f[lz, :n0[1] + 1, :lx + 1, 1] * (xx - lx / 2) * h - f[lz, :n0[1] + 1, :lx + 1, 0] * (yy - n0[1] / 2) * h).sum())), a
    else:
        F = abs(float(f[face].sum()))
    vm = np.zeros(r.shape, np.float32)
    sig = np.zeros(r.shape + (6,), np.float32) if buckle else None
    L.fe_stress(P(u), ctypes.c_double(E0), P(vm), P(sig) if buckle else None)
    m = r > 0.05
    v, wt = vm[m], r[m]
    o = np.argsort(v)
    cw = np.cumsum(wt[o]) / wt.sum()
    p98 = float(v[o][np.searchsorted(cw, 0.98)])
    out = {"k": F / d, "F_yield": F * YIELD / p98, "it": it, "res": res.value}
    if buckle:
        rng = np.random.default_rng(1)
        x = rng.standard_normal(nn) * (fix == 0)
        y = np.zeros(nn)
        hist = []
        for _ in range(buckle):                       # inverse iteration on K x = -lambda Kg x
            L.fe_kg(P(sig), ctypes.c_double(E0), P(x), P(y))
            rhs = -y
            x = np.zeros(nn)
            L.fe_solve(P(x), P(rhs), ctypes.c_double(1e-3), 60, ctypes.byref(res))
            Kx = np.zeros(nn)
            L.fe_force(P(x), P(Kx))
            L.fe_kg(P(sig), ctypes.c_double(E0), P(x), P(y))
            lam = float((x * Kx).sum() / -(x * y).sum())
            hist.append(round(lam * F, 1))
            x /= np.abs(x).max()
            if len(hist) > 3 and lam > 0 and abs(hist[-1] / hist[-2] - 1) < 0.01:
                break
        out["F_buckle"], out["buckle_hist"], out["mode"] = hist[-1], hist, x
    L.fe_free()
    return out


def coarsen(r):
    p = np.pad(r, [(0, s % 2) for s in r.shape])
    return p.reshape(p.shape[0] // 2, 2, p.shape[1] // 2, 2, p.shape[2] // 2, 2).mean(axis=(1, 3, 5))
