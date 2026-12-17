# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Rebar bench: solid 3 x 2 mm bars floating on sparse infill, every 20 mm up, alternating X and Y.

One 60 mm cube, 4 walls, 4 top/bottom layers, 0.2 mm layers, cubic infill.  Each bar is a cutting mesh printed
solid (2 walls and skin lines running along the bar), 3 mm wide, 2 mm tall, wide side flat, and runs into the
part's walls to 0.8 mm from the outside, so the inner walls wrap round its end (the "recess" that keeps it
engaged).  Bar layers at z = 10, 30 and 50 mm: X, Y, X.  Rows also include the fast infill from the shoot-out
(lines doubled + 0.4 mm infill layers) with and without bars.
Scored from the real CuraEngine G-code: weight, time, per-gram proxies squash, side, bend X and bend Y (the cube
as a beam lying along X or Y, loaded from above: where rebar should help), layer bond per gram.
Usage: python tests/bench_rebar.py --cura DIR --settings DIR --out DIR
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import bench_cube  # noqa: E402
import bench_gyroid  # noqa: E402
import run_engine as eng  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

import numpy as np  # noqa: E402

SIDE, BAR_W, BAR_H, SKIN_GAP = 60.0, 3.0, 2.0, 0.8
BAR_Z = (10.0, 30.0, 50.0)


def bar_settings(angle, inside_infill=False):
    if inside_infill:   # infill mesh: the bar just replaces infill, no walls or skins wrap it, no recess
        return {"infill_mesh": True, "wall_line_count": 0, "top_layers": 0, "bottom_layers": 0,
                "infill_sparse_density": 100, "infill_pattern": "lines", "infill_line_distance": 0.4,
                "infill_angles": "[%d]" % angle}
    return {"cutting_mesh": True, "wall_line_count": 2, "top_layers": 20, "bottom_layers": 20,
            "infill_sparse_density": 100, "infill_pattern": "lines", "infill_line_distance": 0.4,
            "skin_angles": "[%d]" % angle}


def bars_mesh(direction, count):
    """All bars running along `direction` ('x' or 'y') in one mesh: `count` per bar layer, evenly spaced."""
    half = SIDE / 2 - SKIN_GAP
    offs = [(-SIDE / 2) + SIDE * (i + 1) / (count + 1) for i in range(count)]
    vs, fs = [], []
    for k, z in enumerate(BAR_Z):
        if ("x" if k % 2 == 0 else "y") != direction:
            continue
        for o in offs:
            if direction == "x":
                v, f = meshes.box(-half, o - BAR_W / 2, z, half, o + BAR_W / 2, z + BAR_H)
            else:
                v, f = meshes.box(o - BAR_W / 2, -half, z, o + BAR_W / 2, half, z + BAR_H)
            fs.append(np.asarray(f) + sum(len(x) for x in vs))
            vs.append(np.asarray(v))
    return np.vstack(vs), np.vstack(fs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    fil_d = float(json.load(open(os.path.join(a.settings, "settings_extruder0.json"))).get("material_diameter", 1.75))
    base = {"top_layers": 4, "bottom_layers": 4, "adhesion_type": "none", "layer_height": bench.LAYER,
            "support_enable": False, "wall_line_count": 4, "infill_sparse_density": 15, "infill_pattern": "cubic"}
    fast = {"infill_sparse_density": 7.5, "infill_multiplier": 2, "infill_sparse_thickness": 0.4}
    v, f = meshes.box(-SIDE / 2, -SIDE / 2, 0, SIDE / 2, SIDE / 2, SIDE)
    part = os.path.join(a.out, "cube60.stl")
    stlio.write_stl(part, v, f)
    variants = [("control_cubic15", {}, 0), ("rebar3_cubic15", {}, 3), ("rebar2_cubic15", {}, 2),
                ("rebar3_cubic13", {"infill_sparse_density": 13}, 3),
                ("fast_x2_thick04", fast, 0), ("rebar3_fast", fast, 3),
                ("rebar3_infillmesh_cubic15", {}, 3), ("rebar3_infillmesh_fast", fast, 3)]
    if a.only:
        variants = [x for x in variants if x[0] in a.only.split(",")]
    rpath = os.path.join(a.out, "bench_rebar.json")
    res = json.load(open(rpath)) if os.path.exists(rpath) else {}
    for name, over, nbars in variants:
        args = ["-l", part]
        if nbars:
            for d, ang in (("x", 0), ("y", 90)):
                bv, bf = bars_mesh(d, nbars)
                bp = os.path.join(a.out, "%s_bars_%s.stl" % (name, d))
                stlio.write_stl(bp, bv, bf)
                args += ["-l", bp]
                for k, val in bar_settings(ang, "infillmesh" in name).items():
                    args += ["-s", "%s=%s" % (k, eng.fmt(val))]
        gcode = os.path.join(a.out, name + ".gcode")
        if not (a.reuse and os.path.exists(gcode)):
            rc, tail = eng.slice_it(a.cura, a.settings, gcode, args, dict(base, **over))
            if rc != 0:
                res[name] = {"engine_tail": tail}
                print(name, "FAILED", tail, flush=True)
                continue
        info = {"bars_per_layer": nbars}
        info.update(eng.analyse(gcode))
        info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
        span = int(round(dict(base, **over).get("infill_sparse_thickness", bench.LAYER) / bench.LAYER))
        vol, dbox = bench.deposit(gcode, fil_d, None, SIDE, fill_span=span)
        info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
        info["squash"], info["side"] = bench_cube.squash(vol), bench_cube.side(vol)
        info["bend_x"] = bench.flat_stiffness(vol, 0)[0]
        info["bend_y"] = bench.flat_stiffness(vol, 1)[0]
        nx = int(round((dbox[2] - dbox[0]) / bench_gyroid.PX))
        ny = int(round((dbox[3] - dbox[1]) / bench_gyroid.PX))
        bond, _ = bench_gyroid.layer_maps(gcode, dbox, (ny, nx), 4 * 0.4 + 0.2, skin_above=SIDE - 2.0, fill_span=span)
        info["bond_per_g"] = round(bond / info["weight_g"], 1)
        res[name] = info
        print(name, json.dumps({k: info[k] for k in ("weight_g", "time_min", "squash", "side", "bend_x", "bend_y",
                                                         "bond_per_g")}), flush=True)
        json.dump(res, open(rpath, "w"), indent=1)
    ctl = res.get("control_cubic15", {})
    for k, info in res.items():
        if "weight_g" in info and "weight_g" in ctl:
            for m in ("weight_g", "time_min", "squash", "side", "bend_x", "bend_y", "bond_per_g"):
                info["rel_" + m] = round(info[m] / ctl[m], 3)
            for m in ("squash", "side", "bend_x", "bend_y"):
                info["per_g_" + m] = round(info["rel_" + m] / info["rel_weight_g"], 3)
    json.dump(res, open(rpath, "w"), indent=1)


if __name__ == "__main__":
    main()
