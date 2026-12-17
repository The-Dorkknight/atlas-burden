# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Tier bench: one 40 mm cube (40 x 40 x 40), no infill, with a central column that joins solid internal slabs.

Rows: 15 % infill control; empty shell; a point-like 8 mm round column; a 20 x 20 mm column (25 % of the footprint)
solid or as a 4 mm walled ring; and 1 or 3 tiers (3 tiers = two 1.2 mm solid slabs at one third and two thirds
height, so each tier is a separate chamber and the top skin never bridges more than the gap beside the column).
Weight and time come from the real CuraEngine G-code; squash and side are the proxies of bench_cube.py;
`wall_buckling` is geometry only (wall height between slabs: Euler buckling load goes as 1 / height squared).
Usage: python tests/bench_tiers.py --cura DIR --settings DIR --out DIR
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import bench_cube  # noqa: E402
import run_engine as eng  # noqa: E402
import core  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

SIDE, H, SLAB = 40.0, 40.0, 1.2
SOLID = {"infill_mesh": True, "wall_line_count": 0, "top_layers": 0, "bottom_layers": 0, "infill_sparse_density": 100,
         "infill_pattern": "lines", "infill_line_distance": 0.4}


def ring_settings(w):
    return dict(core.MODE_SETTINGS["infill"], wall_line_count=w, top_layers=0, bottom_layers=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    fil_d = float(json.load(open(os.path.join(a.settings, "settings_extruder0.json"))).get("material_diameter", 1.75))
    base = {"top_layers": 4, "bottom_layers": 4, "adhesion_type": "none", "layer_height": bench.LAYER,
            "support_enable": False, "wall_line_count": 4}
    v, f = meshes.box(-SIDE / 2, -SIDE / 2, 0, SIDE / 2, SIDE / 2, H)
    part = os.path.join(a.out, "cube.stl")
    stlio.write_stl(part, v, f)

    def part_mesh(name, kind, size):
        if kind == "round":
            mv, mf = bench_cube.cylinder(size / 2.0, H)
        else:
            mv, mf = meshes.box(-size / 2, -size / 2, 0, size / 2, size / 2, H)
        path = os.path.join(a.out, name + ".stl")
        stlio.write_stl(path, mv, mf)
        return path

    def slab_mesh(z0):
        mv, mf = meshes.box(-SIDE / 2, -SIDE / 2, z0, SIDE / 2, SIDE / 2, z0 + SLAB)
        path = os.path.join(a.out, "slab_%g.stl" % z0)
        stlio.write_stl(path, mv, mf)
        return path

    # (name, infill %, column (kind, size, 'solid'|'ring'), tiers)
    variants = [("control_15pc", 15, None, 1), ("shell_0pc", 0, None, 1),
                ("round8_solid_t1", 0, ("round", 8, "solid"), 1),
                ("col25_solid_t1", 0, ("box", 20, "solid"), 1),
                ("col25_ring_t1", 0, ("box", 20, "ring"), 1),
                ("col25_ring_t3", 0, ("box", 20, "ring"), 3),
                ("col25_solid_t3", 0, ("box", 20, "solid"), 3)]
    res = {}
    for name, dens, col, tiers in variants:
        args = ["-l", part]
        sets = []                                                      # (mesh path, settings) pairs in order
        if col:
            kind, size, style = col
            sets.append((part_mesh("col_" + name, kind, size), SOLID if style == "solid" else ring_settings(10)))
        for t in range(1, tiers):
            sets.append((slab_mesh(round(H * t / tiers - SLAB / 2, 1)), SOLID))
        for path, st in sets:
            args += ["-l", path]
            for k, val in st.items():
                args += ["-s", "%s=%s" % (k, eng.fmt(val))]
        gcode = os.path.join(a.out, name + ".gcode")
        if not (a.reuse and os.path.exists(gcode)):
            rc, tail = eng.slice_it(a.cura, a.settings, gcode, args, dict(base, infill_sparse_density=dens))
            if rc != 0:
                res[name] = {"engine_tail": tail}
                print(name, "FAILED", tail, flush=True)
                continue
        info = {"tiers": tiers, "footprint_pct": round(100.0 * (math.pi * 16 if col and col[0] == "round" else (col[1] ** 2 if col else 0)) / SIDE ** 2, 1)}
        info.update(eng.analyse(gcode))
        info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
        vol, _ = bench.deposit(gcode, fil_d, None, H)
        info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
        info["squash"], info["side"] = bench_cube.squash(vol), bench_cube.side(vol)
        info["wall_buckling"] = float(tiers ** 2)
        res[name] = info
        print(name, json.dumps({k: info[k] for k in ("weight_g", "time_min", "squash", "side")}), flush=True)
        if not a.reuse and os.environ.get("BENCH_KEEP_GCODE") != "1":
            os.remove(gcode)
    ctl = res.get("control_15pc", {})
    for k, info in res.items():
        if "weight_g" in info and "weight_g" in ctl:
            for m in ("weight_g", "time_min", "squash", "side"):
                info["rel_" + m] = round(info[m] / ctl[m], 3)
    json.dump(res, open(os.path.join(a.out, "bench_tiers.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
