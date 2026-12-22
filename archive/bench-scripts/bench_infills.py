# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Infill shoot-out on one 40 mm cube: Cura's own patterns, "reinforced" lines, and internal voids.

Same base (4 walls, 4 top/bottom layers, 0.2 mm layers, 15 % unless stated).  Rows:
  patterns     cubic (control), gyroid, cubic subdivision (adaptive), octet, quarter cubic, lightning
  reinforced   Infill Line Multiplier 2 or 3 with the line spacing widened by the same factor, so the weight
               stays the same but every infill line is 2 or 3 lines side by side; Infill Layer Thickness 0.4 mm
               (infill printed every second layer at double height, same weight, thicker lines)
  voids        a 26 mm hollow sphere inside (its own 4 walls, cubic 15 % round it), with and without a 6 mm
               tower up the middle, and a teardrop (sphere with a 45 degree cone roof) that needs no tower
Scored from the real CuraEngine G-code: weight, time, squash, side, layer bond per gram, skin span
(see bench_cube.py and bench_gyroid.py), plus `ceiling_mm` for the voids: widest part of the void's roof that is
flatter than 45 degrees and not held up by the tower (geometry only).
Usage: python tests/bench_infills.py --cura DIR --settings DIR --out DIR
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
import bench_cube  # noqa: E402
import bench_gyroid  # noqa: E402
import run_engine as eng  # noqa: E402
import core  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

SIDE = 40.0
R, CZ, TOWER_R, ROOF_CAP = 13.0, 20.0, 3.0, 36.0


def void_mesh(kind, step=0.4):
    """Closed mesh of the void to cut out: 'sphere', 'sphere_tower' (sphere minus a vertical rod) or 'teardrop'."""
    from skimage.measure import marching_cubes
    lo = (-R - 2, -R - 2, CZ - R - 2)
    hi = (R + 2, R + 2, min(SIDE - 1, CZ + R * math.sqrt(2) + 2))
    axes = [np.arange(a, b + step / 2, step) for a, b in zip(lo, hi)]
    x, y, z = np.meshgrid(*axes, indexing="ij")
    rr = np.sqrt(x ** 2 + y ** 2)
    f = np.sqrt(rr ** 2 + (z - CZ) ** 2) - R                         # < 0 inside the sphere
    if kind.startswith("teardrop"):                                  # cone tangent to the sphere at 45 degrees
        cone = (rr + (z - CZ)) / math.sqrt(2) - R
        cone = np.where(z > CZ + R / math.sqrt(2), cone, f)   # only above the 45 degree tangent line
        f = np.minimum(f, np.maximum(cone, z - ROOF_CAP))
    if kind in ("sphere_tower", "teardrop_tower"):
        f = np.maximum(f, TOWER_R - rr)                              # leave the rod solid
    g = np.pad(f, 1, constant_values=1.0)
    verts, faces, _, _ = marching_cubes(g, 0.0, spacing=(step,) * 3)
    verts += np.array(lo) - step
    return verts, faces[:, ::-1].copy()


def revolve(profile, n=48):
    """Closed solid of revolution about the z axis from a profile [(r, z), ...] that starts and ends on the axis."""
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    verts, faces = [], []
    rings = []
    for r, z in profile:
        if r == 0:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
        else:
            rings.append(list(range(len(verts), len(verts) + n)))
            verts += [(r * math.cos(a), r * math.sin(a), z) for a in ang]
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(n):
            m = (k + 1) % n
            if len(a_) == 1:
                faces.append((a_[0], b_[m], b_[k]))
            elif len(b_) == 1:
                faces.append((a_[k], a_[m], b_[0]))
            else:
                faces += [(a_[k], a_[m], b_[m]), (a_[k], b_[m], b_[k])]
    return np.array(verts, float), np.array(faces, int)


def anchor_tower(skin=0.8, flare=2.0):
    """The 6 mm tower carried on through the infill to both skins, with 45 degree flared feet (an infill mesh)."""
    top = SIDE - skin
    fr = TOWER_R + flare
    return revolve([(0, skin - 0.4), (fr, skin - 0.4), (fr, skin), (TOWER_R, skin + flare), (TOWER_R, top - flare),
                    (fr, top), (fr, top + 0.4), (0, top + 0.4)])


def spokes(width=4.0, height=3.0):
    """Four solid arms at the sphere's equator from the void to the walls, in +X, -X, +Y, -Y (an infill mesh),
    so the sphere's shell is held by the walls as well as by the tower (2026-12-22 re-run)."""
    parts = []
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if sx:
            x0, x1 = sorted((sx * R, sx * SIDE / 2))
            parts.append(meshes.box(x0, -width / 2, CZ - height / 2, x1, width / 2, CZ + height / 2))
        else:
            y0, y1 = sorted((sy * R, sy * SIDE / 2))
            parts.append(meshes.box(-width / 2, y0, CZ - height / 2, width / 2, y1, CZ + height / 2))
    return meshes.merge(*parts)


def ceiling_mm(kind):
    """Widest roof span flatter than 45 degrees that nothing holds up (mm), from the void's shape."""
    if kind.startswith("teardrop"):
        return round(2 * (CZ + R * math.sqrt(2) - ROOF_CAP), 1)      # the flat cap where the cone is cut off
    flat = 2 * R * math.sin(math.radians(45))                        # sphere roof within 45 degrees of the top
    if kind == "sphere_tower":
        return round((flat - 2 * TOWER_R) / 2, 1)                    # ring from the tower to the 45 degree line
    return round(flat, 1)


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
    v, f = meshes.box(-SIDE / 2, -SIDE / 2, 0, SIDE / 2, SIDE / 2, SIDE)
    part = os.path.join(a.out, "cube40.stl")
    stlio.write_stl(part, v, f)
    d15 = lambda pat: eng.with_infill_distance(a.settings, {"infill_sparse_density": 15, "infill_pattern": pat})["infill_line_distance"]  # noqa: E731
    variants = [("cubic_15pc", {}, None), ("gyroid_15pc", {"infill_pattern": "gyroid"}, None),
                ("cubicsubdiv_15pc", {"infill_pattern": "cubicsubdiv"}, None),
                ("octet_15pc", {"infill_pattern": "tetrahedral"}, None),
                ("quarter_cubic_15pc", {"infill_pattern": "quarter_cubic"}, None),
                ("lightning_15pc", {"infill_pattern": "lightning"}, None),
                ("cubic_x2", {"infill_multiplier": 2, "infill_line_distance": 2 * d15("cubic")}, None),
                ("cubic_x3", {"infill_multiplier": 3, "infill_line_distance": 3 * d15("cubic")}, None),
                ("gyroid_x2", {"infill_pattern": "gyroid", "infill_multiplier": 2,
                               "infill_line_distance": 2 * d15("gyroid")}, None),
                ("cubic_thick04", {"infill_sparse_thickness": 0.4}, None),
                ("cubic_x2_thick04", {"infill_multiplier": 2, "infill_line_distance": 2 * d15("cubic"),
                                      "infill_sparse_thickness": 0.4}, None),
                ("sphere_void", {}, "sphere"), ("sphere_void_tower", {}, "sphere_tower"),
                ("teardrop_void", {}, "teardrop"),
                # 0.5.0 re-run: the tower above ended at the sphere wall, i.e. floating in the infill; here it
                # carries on to both skins with stalagmite / stalactite feet (Matthew 2026-12-22)
                ("sphere_void_tower_anchored", {}, "sphere_tower+anchor"),
                # 2026-12-22: nothing left dangling in the infill: tower to both skins AND four arms to the walls
                ("sphere_void_tethered", {}, "sphere_tower+anchor+spokes"),
                ("teardrop_void_anchored", {}, "teardrop_tower+anchor")]
    if a.only:
        variants = [x for x in variants if x[0] in a.only.split(",")]
    rpath = os.path.join(a.out, "bench_infills.json")
    res = json.load(open(rpath)) if os.path.exists(rpath) else {}
    for name, over, void in variants:
        args = ["-l", part]
        info = {}
        if void:
            anchored = "+anchor" in void
            with_spokes = "+spokes" in void
            void = void.split("+")[0]
            vv, vf = void_mesh(void)
            vp = os.path.join(a.out, name + "_void.stl")
            stlio.write_stl(vp, vv, vf)
            args += ["-l", vp]
            for k, val in core.MODE_SETTINGS["void"].items():
                args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            info["ceiling_mm"] = ceiling_mm(void)
            if anchored:
                tv, tf = anchor_tower()
                tp = os.path.join(a.out, name + "_tower.stl")
                stlio.write_stl(tp, tv, tf)
                args += ["-l", tp]
                for k, val in core.ANCHOR_SETTINGS.items():
                    args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            if with_spokes:
                sv, sf = spokes()
                spp = os.path.join(a.out, name + "_spokes.stl")
                stlio.write_stl(spp, sv, sf)
                args += ["-l", spp]
                for k, val in core.ANCHOR_SETTINGS.items():
                    args += ["-s", "%s=%s" % (k, eng.fmt(val))]
        gcode = os.path.join(a.out, name + ".gcode")
        if not (a.reuse and os.path.exists(gcode)):
            rc, tail = eng.slice_it(a.cura, a.settings, gcode, args, dict(base, **over))
            if rc != 0:
                res[name] = {"engine_tail": tail}
                print(name, "FAILED", tail, flush=True)
                continue
        info.update(eng.analyse(gcode))
        info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
        span = int(round(over.get("infill_sparse_thickness", bench.LAYER) / bench.LAYER))
        vol, dbox = bench.deposit(gcode, fil_d, None, SIDE, fill_span=span)
        info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
        info["squash"], info["side"] = bench_cube.squash(vol), bench_cube.side(vol)
        inner = vol[5:-5, 5:-5, 4:-4]                                  # inside the 4 walls, between the skins
        info["weakest_core_mm2"] = round(float(inner.sum(axis=(0, 1)).min()) / bench.LAYER, 1)
        nx = int(round((dbox[2] - dbox[0]) / bench_gyroid.PX))
        ny = int(round((dbox[3] - dbox[1]) / bench_gyroid.PX))
        bond, span = bench_gyroid.layer_maps(gcode, dbox, (ny, nx), 4 * 0.4 + 0.2, skin_above=SIDE - 2.0, fill_span=span)
        info["bond_per_g"] = round(bond / info["weight_g"], 1)
        info["skin_span_mm"] = round(span, 1)
        res[name] = info
        print(name, json.dumps({k: info[k] for k in ("weight_g", "time_min", "squash", "side", "bond_per_g",
                                                         "skin_span_mm")}), flush=True)
        json.dump(res, open(rpath, "w"), indent=1)
        if os.environ.get("BENCH_KEEP_GCODE") != "1" and not a.reuse:
            os.remove(gcode)
    ctl = res.get("cubic_15pc", {})
    for k, info in res.items():
        if "weight_g" in info and "weight_g" in ctl:
            for m in ("weight_g", "time_min", "squash", "side", "bond_per_g", "weakest_core_mm2"):
                if m in info and m in ctl:
                    info["rel_" + m] = round(info[m] / ctl[m], 3)
            for m in ("squash", "side", "weakest_core_mm2"):
                if "rel_" + m not in info:
                    continue
                info["per_g_" + m] = round(info["rel_" + m] / info["rel_weight_g"], 3)
    json.dump(res, open(rpath, "w"), indent=1)


if __name__ == "__main__":
    main()
