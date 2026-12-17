# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Weight / time / stiffness bench: a plain control against the skeleton modes, in the REAL CuraEngine.

Every variant shares the same base settings (layer height, top/bottom layers, infill pattern, 15 % infill);
only the walls and the pockets/ribs differ.  Weight and time come straight from the G-code.  Stiffness is a
PROXY worked out from the G-code itself (where plastic was really laid down), never a measured strength:
  flat   - beam-section estimate: plate loaded flatwise as a simply supported beam, 1/compliance (relative)
  rack   - 2-D in-plane shear (racking) of the plate, finite elements on the laid-down density map
  bend   - 2-D in-plane three-point bend of the plate as a deep beam, same method
Usage: python tests/bench.py --cura <unpacked Cura> --settings <dump dir> --out <dir>
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_engine as eng  # noqa: E402
import core  # noqa: E402  (run_engine put the plug-in folder on the path)
import meshes  # noqa: E402
import stlio  # noqa: E402

PLATE = (60.0, 60.0, 12.0)
LAYER = 0.2
CELL = 0.4          # laid-down plastic is binned at one line width in x, y
FE_H = 0.8          # finite-element size (mm); a 2.5 mm tip radius is about three elements
PLA_G_PER_MM3 = 1.24e-3
LW = 0.4


# ---------------------------------------------------------------- laid-down plastic from G-code
def deposit(gcode, filament_d, box=None, height=None, fill_span=1):
    """Return (volume grid [ix, iy, iz] in mm^3, box) from every extruding move."""
    area = math.pi * (filament_d / 2.0) ** 2
    segs = [m for m in eng._moves(gcode) if m[7] > 0]
    xs = [m[3] for m in segs] + [m[5] for m in segs]
    ys = [m[4] for m in segs] + [m[6] for m in segs]
    if box is None:
        box = (min(xs) - LW / 2, min(ys) - LW / 2, max(xs) + LW / 2, max(ys) + LW / 2)
    nx = int(round((box[2] - box[0]) / CELL))
    ny = int(round((box[3] - box[1]) / CELL))
    nz = int(round((height or PLATE[2]) / LAYER))
    vol = np.zeros((nx, ny, nz), dtype=np.float32)
    for layer, kind, z, x0, y0, x1, y1, e in segs:
        iz = min(nz - 1, max(0, int(round(z / LAYER)) - 1))
        length = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(length / 0.1))
        t = (np.arange(n) + 0.5) / n
        px = x0 + (x1 - x0) * t
        py = y0 + (y1 - y0) * t
        ix = np.clip(((px - box[0]) / CELL).astype(int), 0, nx - 1)
        iy = np.clip(((py - box[1]) / CELL).astype(int), 0, ny - 1)
        span = fill_span if kind == "FILL" else 1          # thick infill fills the layers below it too
        for k in range(span):
            np.add.at(vol[:, :, max(0, iz - k)], (ix, iy), e * area / n / span)
    return vol, box


# ---------------------------------------------------------------- flatwise beam-section proxy
def flat_stiffness(vol, axis, p=1.0):
    """1/compliance of a simply supported beam along `axis` (0 = x, 1 = y) with a unit central load, E = 1."""
    v = vol if axis == 0 else vol.transpose(1, 0, 2)
    occ = np.clip(v / (CELL * CELL * LAYER), 0.0, 1.0) ** p        # fill fraction per cell, stiffness weight E = fill^p
    nx, ny, nz = occ.shape
    z = (np.arange(nz) + 0.5) * LAYER
    dA = CELL * LAYER
    a = occ.sum(axis=1) * dA                                         # [ix, iz] area per section row
    area = a.sum(axis=1)
    zbar = (a * z).sum(axis=1) / np.maximum(area, 1e-9)
    inertia = (a * (z[None, :] - zbar[:, None]) ** 2).sum(axis=1)
    inertia = np.maximum(inertia, 1e-3)
    x = (np.arange(nx) + 0.5) * CELL
    L = nx * CELL
    m = np.minimum(x, L - x) / 2.0
    compliance = float((m ** 2 / inertia).sum() * CELL)
    return 1.0 / compliance, float(inertia.min())


# ---------------------------------------------------------------- 2-D in-plane finite elements
def _q4_ke(nu=0.3):
    g = 1.0 / math.sqrt(3.0)
    d = (1.0 / (1 - nu ** 2)) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    ke = np.zeros((8, 8))
    for xi in (-g, g):
        for eta in (-g, g):
            dn = 0.25 * np.array([[-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)],
                                  [-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]])
            b = np.zeros((3, 8))
            b[0, 0::2] = dn[0]
            b[1, 1::2] = dn[1]
            b[2, 0::2] = dn[1]
            b[2, 1::2] = dn[0]
            ke += b.T @ d @ b           # unit element, unit thickness, J = 1 (stiffness is scale free)
    return ke


def density_map(vol):
    """Mean fill through the thickness on an FE_H grid: 1 = solid plastic all the way, 0 = empty."""
    nx, ny, _ = vol.shape
    step = int(round(FE_H / CELL))
    n_x, n_y = nx // step, ny // step
    s = vol[:n_x * step, :n_y * step].sum(axis=2).reshape(n_x, step, n_y, step).sum(axis=(1, 3))
    return np.clip(s / (FE_H * FE_H * PLATE[2]), 0.0, 1.0)


def fe_inplane(rho, p=1.0):
    nx, ny = rho.shape
    ke = _q4_ke()
    node = lambda i, j: i * (ny + 1) + j                                   # noqa: E731
    ei, ej = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    n0, n1 = node(ei, ej), node(ei + 1, ej)
    n2, n3 = node(ei + 1, ej + 1), node(ei, ej + 1)
    enodes = np.stack([n0, n1, n2, n3], axis=-1).reshape(-1, 4)
    edof = np.stack([2 * enodes[:, 0], 2 * enodes[:, 0] + 1, 2 * enodes[:, 1], 2 * enodes[:, 1] + 1,
                     2 * enodes[:, 2], 2 * enodes[:, 2] + 1, 2 * enodes[:, 3], 2 * enodes[:, 3] + 1], axis=1)
    e_mod = 1e-3 + (1 - 1e-3) * rho.reshape(-1) ** p
    rows = np.repeat(edof, 8, axis=1).reshape(-1)
    cols = np.tile(edof, (1, 8)).reshape(-1)
    vals = (e_mod[:, None] * ke.reshape(1, -1)).reshape(-1)
    ndof = 2 * (nx + 1) * (ny + 1)
    kmat = sp.coo_matrix((vals, (rows, cols)), shape=(ndof, ndof)).tocsc()

    def solve(fixed, values, loaded):
        """Prescribed displacements (dof -> value) on `fixed`; returns stiffness = reaction on `loaded` dofs / mean value."""
        fixed = np.asarray(fixed)
        vals_fixed = np.asarray(values, dtype=float)
        free = np.setdiff1d(np.arange(ndof), fixed)
        u = np.zeros(ndof)
        u[fixed] = vals_fixed
        rhs = -(kmat[free][:, fixed] @ vals_fixed)
        u[free] = spl.spsolve(kmat[free][:, free].tocsc(), rhs)
        react = kmat @ u
        return float(sum(react[d] for d in loaded))

    # rack: bottom edge fixed, the whole top edge pushed 1 mm sideways like a rigid platen; stiffness = reaction force
    bottom = [node(i, 0) for i in range(nx + 1)]
    top = [node(i, ny) for i in range(nx + 1)]
    fixed = [d for n in bottom for d in (2 * n, 2 * n + 1)] + [d for n in top for d in (2 * n, 2 * n + 1)]
    vals = [0.0] * (2 * len(bottom)) + [d for n in top for d in (1.0, 0.0)]
    k_rack = solve(fixed, vals, [2 * n for n in top])
    # bend: a 6 mm wide support patch at each bottom corner (left one also holds x), a rigid 12 mm nose pushed down 1 mm
    sup = int(round(6.0 / FE_H))
    nose = int(round(6.0 / FE_H))
    fixed, vals = [], []
    for i in range(sup + 1):
        fixed += [2 * node(i, 0) + 1, 2 * node(nx - i, 0) + 1]
        vals += [0.0, 0.0]
    fixed.append(2 * node(0, 0))
    vals.append(0.0)
    loaded = []
    for d in range(-nose, nose + 1):
        n = node(nx // 2 + d, ny)
        fixed.append(2 * n + 1)
        vals.append(-1.0)
        loaded.append(2 * n + 1)
    k_bend = -solve(fixed, vals, loaded)
    return k_rack, k_bend


# ---------------------------------------------------------------- bench
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="comma list of variant names to run")
    ap.add_argument("--exp", type=float, default=1.0,
                    help="stiffness exponent: E = fill^exp (1 = infill acts like straight struts, 2 = bending-dominated foam)")
    ap.add_argument("--reuse", action="store_true", help="re-score existing G-code instead of slicing again")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    v, f = meshes.box(-30, -30, 0, 30, 30, 12)
    stlio.write_stl(os.path.join(a.out, "part.stl"), v, f)
    ext = json.load(open(os.path.join(a.settings, "settings_extruder0.json")))
    fil_d = float(ext.get("material_diameter", 1.75))
    base = {"top_layers": 4, "bottom_layers": 4, "adhesion_type": "none", "layer_height": LAYER,
            "support_enable": False, "infill_sparse_density": 15}

    def rib(w):
        return core.rib_for_walls(w, LW)
    # (name, walls, skeleton params or None); ribs follow the walls exactly like the plug-in does
    variants = [
        ("control_4w", 4, None),
        ("bays_4w_floor", 4, core.SkelParams(layout="bays", rib=rib(4))),
        ("bays_4w_through", 4, core.SkelParams(layout="bays", rib=rib(4), floor=0.0)),
        ("lattice24_4w_floor", 4, core.SkelParams(layout="lattice", size=24, rib=rib(4))),
        ("control_5w", 5, None),
        ("bays_5w_floor", 5, core.SkelParams(layout="bays", rib=rib(5))),
        ("control_6w", 6, None),
        ("bays_6w_floor", 6, core.SkelParams(layout="bays", rib=rib(6))),
    ]
    # no-infill lattices: ribs are 2 x walls x line width, the model's walls follow, infill off (compared with control_4w)
    for lat in (24, 16):
        for w in (5, 6, 8):
            if lat == 16 and w != 5:
                continue
            variants.append(("lattice%d_%dw_noinfill" % (lat, w), w, core.SkelParams(layout="lattice", size=lat, rib=rib(w))))
    variants.append(("lattice24_5w_noinfill_through", 5, core.SkelParams(layout="lattice", size=24, rib=rib(5), floor=0.0)))
    if a.only:
        keep = set(a.only.split(","))
        variants = [x for x in variants if x[0] in keep]
    res_path = os.path.join(a.out, "bench_report.json" if a.exp == 1.0 else "bench_report_exp%g.json" % a.exp)
    res = json.load(open(res_path)) if os.path.exists(res_path) else {}
    box = None
    for name, walls, sk in variants:
        t0 = time.time()
        over = dict(base, wall_line_count=walls)
        if "noinfill" in name:
            over["infill_sparse_density"] = 0
        mesh_args = ["-l", os.path.join(a.out, "part.stl")]
        info = {"walls": walls, "infill_pct": over["infill_sparse_density"]}
        if sk:
            plan = core.plan_skeleton(v, f, sk)
            tv, tf = core.pockets_mesh(plan.pockets)
            stlio.write_stl(os.path.join(a.out, name + "_cut.stl"), tv, tf)
            mesh_args += ["-l", os.path.join(a.out, name + "_cut.stl")]
            for k, val in core.MODE_SETTINGS["void"].items():
                mesh_args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            info.update(plan.summary())
            info["rib_mm"] = sk.rib
        gcode = os.path.join(a.out, name + ".gcode")
        if a.reuse and os.path.exists(gcode):
            rc, tail = 0, ""
        else:
            rc, tail = eng.slice_it(a.cura, a.settings, gcode, mesh_args, over)
        info["engine_rc"] = rc
        if rc != 0 or not os.path.exists(gcode):
            info["engine_tail"] = tail
            res[name] = info
            print(name, "FAILED", tail, flush=True)
            continue
        info.update(eng.analyse(gcode))
        info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
        vol, box = deposit(gcode, fil_d, box)
        total = float(vol.sum())
        info["plastic_mm3"] = round(total, 0)
        info["weight_g"] = round(total * PLA_G_PER_MM3, 2)
        kx, ix = flat_stiffness(vol, 0, a.exp)
        ky, iy = flat_stiffness(vol, 1, a.exp)
        info["flat"] = min(kx, ky)
        k_rack, k_bend = fe_inplane(density_map(vol), a.exp)
        info["rack"], info["bend"] = k_rack, k_bend
        info["bench_s"] = round(time.time() - t0, 1)
        res[name] = info
        print(name, json.dumps({k: info[k] for k in ("weight_g", "time_min", "flat", "rack", "bend")}), flush=True)
        if os.environ.get("BENCH_KEEP_GCODE") != "1" and not a.reuse:
            os.remove(gcode)
        json.dump(res, open(res_path, "w"), indent=1)
    # relative columns against the control with the same wall count
    for name, info in res.items():
        if "weight_g" not in info:
            continue
        ctl = res.get("control_4w" if "noinfill" in name else "control_%dw" % info["walls"])
        if ctl and "weight_g" in ctl:
            for k in ("weight_g", "time_min", "flat", "rack", "bend"):
                info["rel_" + k] = round(info[k] / ctl[k], 3)
            for k in ("flat", "rack", "bend"):
                info["per_gram_" + k] = round((info[k] / info["weight_g"]) / (ctl[k] / ctl["weight_g"]), 3)
    json.dump(res, open(res_path, "w"), indent=1)


if __name__ == "__main__":
    main()
