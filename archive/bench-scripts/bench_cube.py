# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Cube bench: plain infill against a hollow shell with a central wall-only pillar, at several heights.

Same base for every row (40 x 40 mm footprint, 4 walls, 4 top/bottom layers, 0.2 mm layers, cubic infill).
Control: 15 % infill.  Others: infill 0 %, optionally a central pillar (an infill mesh printed as concentric walls
only: a pillar of diameter D needs D / (2 x 0.4) walls).  Weight and time come from the real CuraEngine G-code;
stiffness is a proxy from the plastic laid down (never a print test):
  squash - vertical compression, layers as springs in series (1 / sum of dz / area)
  side   - sideways load on top as a cantilever from the base (section moments summed layer by layer)
Usage: python tests/bench_cube.py --cura DIR --settings DIR --out DIR [--heights 20,40,60]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import run_engine as eng  # noqa: E402
import core  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

SIDE = 40.0


def cylinder(r, h, n=48):
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ring = np.stack([r * np.cos(ang), r * np.sin(ang)], axis=1)
    v = [(x, y, 0.0) for x, y in ring] + [(x, y, h) for x, y in ring] + [(0, 0, 0.0), (0, 0, h)]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(i, j, n + j), (i, n + j, n + i), (2 * n, j, i), (2 * n + 1, n + i, n + j)]
    return np.array(v, dtype=float), np.array(f, dtype=int)


def squash(vol):
    area = vol.sum(axis=(0, 1)) / bench.LAYER                      # plastic area per layer, mm^2
    return 1.0 / float((bench.LAYER / np.maximum(area, 1e-3)).sum())


def side(vol):
    occ = np.clip(vol / (bench.CELL * bench.CELL * bench.LAYER), 0, 1)
    nx, ny, nz = occ.shape
    x = (np.arange(nx) + 0.5) * bench.CELL
    col = occ.sum(axis=1) * bench.CELL                             # [ix, iz] area slices
    a = col.sum(axis=0)
    xbar = (col * x[:, None]).sum(axis=0) / np.maximum(a, 1e-9)
    inertia = np.maximum((col * (x[:, None] - xbar[None, :]) ** 2).sum(axis=0), 1e-3)
    z = (np.arange(nz) + 0.5) * bench.LAYER
    lever = (nz * bench.LAYER) - z                                  # tip load at the top, fixed base
    return 1.0 / float((lever ** 2 / inertia).sum() * bench.LAYER)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--heights", default="20,40,60")
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ext = json.load(open(os.path.join(a.settings, "settings_extruder0.json")))
    fil_d = float(ext.get("material_diameter", 1.75))
    base = {"top_layers": 4, "bottom_layers": 4, "adhesion_type": "none", "layer_height": bench.LAYER,
            "support_enable": False, "wall_line_count": 4}
    res = {}
    for hh in [float(x) for x in a.heights.split(",")]:
        v, f = meshes.box(-SIDE / 2, -SIDE / 2, 0, SIDE / 2, SIDE / 2, hh)
        part = os.path.join(a.out, "cube_%g.stl" % hh)
        stlio.write_stl(part, v, f)
        variants = [("control_15pc", 15, None), ("shell_0pc", 0, None)]
        for d in (8, 14):
            variants.append(("pillar%d_0pc" % d, 0, d))
        for name, dens, pillar in variants:
            key = "h%g_%s" % (hh, name)
            mesh_args = ["-l", part]
            over = dict(base, infill_sparse_density=dens)
            if pillar:
                pv, pf = cylinder(pillar / 2.0, hh)
                pp = os.path.join(a.out, "pillar_%g_%d.stl" % (hh, pillar))
                stlio.write_stl(pp, pv, pf)
                mesh_args += ["-l", pp]
                walls = int(math.ceil(pillar / (2 * bench.LW)))
                for k, val in dict(core.MODE_SETTINGS["infill"], wall_line_count=walls).items():
                    mesh_args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            gcode = os.path.join(a.out, key + ".gcode")
            if not (a.reuse and os.path.exists(gcode)):
                rc, tail = eng.slice_it(a.cura, a.settings, gcode, mesh_args, over)
                if rc != 0:
                    res[key] = {"engine_tail": tail}
                    print(key, "FAILED", tail, flush=True)
                    continue
            info = {"height": hh, "name": name}
            info.update(eng.analyse(gcode))
            info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
            vol, _ = bench.deposit(gcode, fil_d, None, hh)
            info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
            info["squash"], info["side"] = squash(vol), side(vol)
            res[key] = info
            print(key, json.dumps({k: info[k] for k in ("weight_g", "time_min", "squash", "side")}), flush=True)
            if not a.reuse and os.environ.get("BENCH_KEEP_GCODE") != "1":
                os.remove(gcode)
    for k, info in res.items():
        ctl = res.get("h%g_control_15pc" % info.get("height", 0))
        if ctl and "weight_g" in info and "weight_g" in ctl:
            for m in ("weight_g", "time_min", "squash", "side"):
                info["rel_" + m] = round(info[m] / ctl[m], 3)
    json.dump(res, open(os.path.join(a.out, "bench_cube.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
