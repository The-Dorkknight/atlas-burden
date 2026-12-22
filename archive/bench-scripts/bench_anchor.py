# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Anchored-tube bench: tubes that float in the infill against tubes that run skin to skin with flared feet.

Matthew's point (2026-12-22): a tube that stops 2.5 mm short of the top and bottom skins only touches the thin
sparse infill, so it carries nothing. This bench slices the same box in the REAL CuraEngine with
  plain        - 10 % infill, no tubes (control)
  floating     - the 0.4.0 planner: tubes stop keep_out short of every surface (cone tips in the infill)
  anchored     - 0.5.0 planner: each tube runs from the top of the bottom skin to the underside of the top skin
  anchored_flare - as anchored, plus solid "stalagmite" / "stalactite" feet (45 deg flare, 2 mm wider than the
                 tube wall where it meets the skin) printed as a 100 % infill mesh round each tube end
and scores the G-code (proxies, never print tests):
  weight, time        - from the G-code
  squash, side        - bench_cube.py proxies for the whole part
  core_squash         - squash of the inside only (outer walls removed): what the tubes add
  weakest_core_mm2    - the smallest plastic area of any layer inside the walls (where it breaks in compression)
  columns_mm2         - plan area (0.8 mm cells, at least half full) inside the walls with plastic in EVERY layer from bottom skin to top skin
                        (a continuous load path between the skins; floating tubes score 0 here)
  skin_span_mm        - widest unsupported span under the top skin (bench_gyroid.layer_maps)
Usage: python tests/bench_anchor.py --cura DIR --settings DIR --out DIR [--part box|plate]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import bench_cube  # noqa: E402
import bench_gyroid  # noqa: E402
import run_engine as eng  # noqa: E402
import core  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

PARTS = {"box": (40.0, 40.0, 30.0), "plate": (60.0, 60.0, 12.0)}
WALLS, SKIN_LAYERS = 2, 4


def core_metrics(vol, walls_mm, skin_layers):
    inset = int(round(walls_mm / bench.CELL))
    inner = vol[inset:-inset, inset:-inset, skin_layers:-skin_layers]
    area = inner.sum(axis=(0, 1)) / bench.LAYER
    core_squash = 1.0 / float((bench.LAYER / np.maximum(area, 1e-3)).sum())
    nx2, ny2 = inner.shape[0] // 2 * 2, inner.shape[1] // 2 * 2          # 0.8 mm cells: a two-wall tube ring
    pooled = inner[:nx2, :ny2].reshape(nx2 // 2, 2, ny2 // 2, 2, -1).sum(axis=(1, 3))
    occ = pooled / (4 * bench.CELL * bench.CELL * bench.LAYER)
    columns = float((occ.min(axis=2) >= 0.5).sum()) * 4 * bench.CELL * bench.CELL
    return core_squash, float(area.min()), columns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--part", default="box", choices=sorted(PARTS))
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    sx, sy, sz = PARTS[a.part]
    v, f = meshes.box(-sx / 2, -sy / 2, 0, sx / 2, sy / 2, sz)
    part = os.path.join(a.out, "part_%s.stl" % a.part)
    stlio.write_stl(part, v, f)
    fil_d = float(json.load(open(os.path.join(a.settings, "settings_extruder0.json"))).get("material_diameter", 1.75))
    over = {"support_enable": False, "infill_sparse_density": 10, "wall_line_count": WALLS,
            "top_layers": SKIN_LAYERS, "bottom_layers": SKIN_LAYERS, "adhesion_type": "none",
            "layer_height": bench.LAYER}
    skin_mm = SKIN_LAYERS * bench.LAYER
    wall_mm = WALLS * 0.4
    variants = [("plain", None, False), ("floating", core.Params(anchor=False), False),
                ("anchored", core.Params(skin_mm=skin_mm, wall_mm=wall_mm), False),
                ("anchored_flare", core.Params(skin_mm=skin_mm, wall_mm=wall_mm), True),
                # smaller feet: less plastic
                ("anchored_flare1", core.Params(skin_mm=skin_mm, wall_mm=wall_mm, flare=1.0), True),
                # weight-matched controls: just more infill, no tubes
                ("plain_20pc", None, False), ("plain_30pc", None, False)]
    rpath = os.path.join(a.out, "bench_anchor_%s.json" % a.part)
    res = {}
    for name, p, flare in variants:
        args = ["-l", part]
        info = {}
        if p is not None:
            plan = core.find_tubes(v, f, p)
            info.update(plan.summary())
            if not plan.tubes:
                res[name] = dict(info, note="no tubes fit", notes=plan.notes)
                print(name, "no tubes", plan.notes, flush=True)
                continue
            tv, tf = core.tubes_mesh(plan.tubes, 16)
            tp = os.path.join(a.out, "%s_%s_tubes.stl" % (a.part, name))
            stlio.write_stl(tp, tv, tf)
            args += ["-l", tp]
            for k, val in core.MODE_SETTINGS["void"].items():
                args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            if flare:
                av, af = core.anchors_mesh(plan.tubes, p)
                fp = os.path.join(a.out, "%s_%s_feet.stl" % (a.part, name))
                stlio.write_stl(fp, av, af)
                args += ["-l", fp]
                for k, val in core.ANCHOR_SETTINGS.items():
                    args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            info["tube_z"] = [round(plan.tubes[0].z0, 2), round(plan.tubes[0].z1, 2)]
        gcode = os.path.join(a.out, "%s_%s.gcode" % (a.part, name))
        if not (a.reuse and os.path.exists(gcode)):
            dens = {"plain_20pc": 20, "plain_30pc": 30}.get(name)
            rc, tail = eng.slice_it(a.cura, a.settings, gcode, args,
                                    dict(over, infill_sparse_density=dens) if dens else over)
            if rc != 0:
                res[name] = dict(info, engine_tail=tail)
                print(name, "FAILED", tail, flush=True)
                continue
        info.update(eng.analyse(gcode))
        info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
        vol, dbox = bench.deposit(gcode, fil_d, None, sz)
        info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
        info["squash"], info["side"] = bench_cube.squash(vol), bench_cube.side(vol)
        cs, weak, cols = core_metrics(vol, wall_mm + 0.2, SKIN_LAYERS)
        info["core_squash"], info["weakest_core_mm2"], info["columns_mm2"] = cs, round(weak, 1), round(cols, 1)
        nx = int(round(sx / bench_gyroid.PX))
        ny = int(round(sy / bench_gyroid.PX))
        bond, span = bench_gyroid.layer_maps(gcode, dbox, (ny, nx), wall_mm + 0.2,
                                             skin_above=sz / 2)
        info["bond_per_g"] = round(bond / info["weight_g"], 1)
        info["skin_span_mm"] = round(span, 1)
        res[name] = info
        print(name, json.dumps({k: info.get(k) for k in ("tubes", "weight_g", "time_min", "squash", "core_squash",
                                                          "weakest_core_mm2", "columns_mm2", "skin_span_mm")}), flush=True)
    ctl = res.get("plain", {})
    for name, info in res.items():
        if "weight_g" not in info or "weight_g" not in ctl:
            continue
        for m in ("weight_g", "time_min", "squash", "side", "core_squash", "weakest_core_mm2", "bond_per_g"):
            info["rel_" + m] = round(info[m] / ctl[m], 3) if ctl[m] else None
        for m in ("squash", "side", "core_squash", "weakest_core_mm2"):
            info["per_gram_" + m] = round((info[m] / info["weight_g"]) / (ctl[m] / ctl["weight_g"]), 3)
    json.dump(res, open(rpath, "w"), indent=1)


if __name__ == "__main__":
    main()
