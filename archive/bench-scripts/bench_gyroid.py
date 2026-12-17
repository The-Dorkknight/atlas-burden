# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Thick gyroid bench: Cura's own single-line infill against a few big gyroid cells with thick walls.

One 60 mm cube, 4 walls, 4 top/bottom layers, 0.2 mm layers.  Controls: 15 % cubic and 15 % gyroid (Cura's own,
one line wide).  Thick gyroid: a gyroid SHEET (|f| < c) made as a mesh and added as an infill mesh printed solid,
with the model's own infill off.  Period 20 mm gives 3 cells up the 60 mm cube (100 mm / 3 = 33 mm is the same idea
for a 100 mm block); c is solved so the sheet fills the same 15 % of the volume, so the walls come out about
1 mm (20 mm period) or 1.5 mm (30 mm period) thick: 5 to 7 layers, 2.5 to 3.5 lines.
Scored from the real CuraEngine G-code (no print test):
  weight, time      - from the G-code
  bond              - layer-to-layer contact: area where a layer's lines sit on the layer below, inside the walls,
                      per gram of plastic (single slanted lines only partly overlap the line under them)
  squash, side      - the stiffness proxies of bench_cube.py
  span              - widest gap the top skin has to bridge (from the last layer under the skin)
Usage: python tests/bench_gyroid.py --cura DIR --settings DIR --out DIR
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import bench_cube  # noqa: E402
import run_engine as eng  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

SIDE = 60.0
FAST = 50.0                   # infill speed in the resolved profile (mm/s)
PX = 0.1                      # raster pixel for the bond and span maps (mm)
SHEET = {"infill_mesh": True, "wall_line_count": 2, "top_layers": 0, "bottom_layers": 0,
         "infill_sparse_density": 100, "infill_pattern": "lines", "infill_line_distance": 0.4}


def gyroid_sheet(period, frac, step=0.5, lo=(-SIDE / 2, -SIDE / 2, 0.0), hi=(SIDE / 2, SIDE / 2, SIDE)):
    """Closed triangle mesh of the gyroid sheet |f| < c that fills `frac` of the box; returns verts, faces, c."""
    from skimage.measure import marching_cubes
    axes = [np.arange(a, b + step / 2, step) for a, b in zip(lo, hi)]
    x, y, z = np.meshgrid(*axes, indexing="ij")
    k = 2 * math.pi / period
    f = np.abs(np.sin(k * x) * np.cos(k * y) + np.sin(k * y) * np.cos(k * z) + np.sin(k * z) * np.cos(k * x))
    c = float(np.quantile(f, frac))                 # this level holds exactly `frac` of the samples
    g = f - c
    g = np.pad(g, 1, constant_values=1.0)           # closed at the box faces
    verts, faces, _, _ = marching_cubes(g, 0.0, spacing=(step, step, step))
    verts += np.array(lo) - step
    return verts, faces[:, ::-1].copy(), c


def layer_maps(gcode, box, ny_nx, walls_mm, skin_above=SIDE / 2, fill_span=1):
    """Rasterise every layer (0.4 mm lines) and return bond area (mm^2) inside the walls and the skin span (mm)."""
    by_layer = defaultdict(list)
    zs = {}
    for layer, kind, z, x0, y0, x1, y1, e in eng._moves(gcode):
        if e > 0:
            for k in range(fill_span if kind == "FILL" else 1):   # thick infill also stands in the layers below
                by_layer[layer - k].append((kind, x0, y0, x1, y1))
            zs.setdefault(layer, z)
    ny, nx = ny_nx
    inset = int(round(walls_mm / PX))
    inner = np.zeros((ny, nx), dtype=bool)
    inner[inset:ny - inset, inset:nx - inset] = True
    prev = None
    bond = 0.0
    layers = sorted(by_layer)
    top_skin = [l for l in layers if any(k == "SKIN" for k, *_ in by_layer[l]) and zs[l] > skin_above]
    skin_start = min(top_skin) if top_skin else layers[-1]
    span = 0.0
    for layer in layers:
        img = Image.new("1", (nx, ny), 0)
        d = ImageDraw.Draw(img)
        for kind, x0, y0, x1, y1 in by_layer[layer]:
            d.line([((x0 - box[0]) / PX, (y0 - box[1]) / PX), ((x1 - box[0]) / PX, (y1 - box[1]) / PX)],
                   fill=1, width=int(round(0.4 / PX)))
        cur = np.array(img, dtype=bool)
        if prev is not None:
            bond += float((cur & prev & inner).sum()) * PX * PX
        if layer == skin_start - 1:
            empty = inner & ~cur
            span = 2.0 * float(ndimage.distance_transform_edt(empty).max()) * PX
        prev = cur
    return bond, span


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
            "support_enable": False, "wall_line_count": 4}
    v, f = meshes.box(-SIDE / 2, -SIDE / 2, 0, SIDE / 2, SIDE / 2, SIDE)
    part = os.path.join(a.out, "cube60.stl")
    stlio.write_stl(part, v, f)
    variants = [("cubic_15pc", {"infill_sparse_density": 15, "infill_pattern": "cubic"}, None),
                ("gyroid_15pc", {"infill_sparse_density": 15, "infill_pattern": "gyroid"}, None),
                ("thick_gyroid_p20", {"infill_sparse_density": 0}, 20.0),
                ("thick_gyroid_p30", {"infill_sparse_density": 0}, 30.0),
                ("thick_gyroid_p20_fast", {"infill_sparse_density": 0}, 20.0),
                ("thick_gyroid_p30_fast", {"infill_sparse_density": 0}, 30.0),
                ("thick_gyroid_p20_walls_fast", {"infill_sparse_density": 0}, 20.0)]
    if a.only:
        variants = [x for x in variants if x[0] in a.only.split(",")]
    rpath = os.path.join(a.out, "bench_gyroid.json")
    res = json.load(open(rpath)) if os.path.exists(rpath) else {}
    for name, over, period in variants:
        args = ["-l", part]
        info = {}
        if period:
            sv, sf, c = gyroid_sheet(period, 0.15)
            sp_ = os.path.join(a.out, name + "_sheet.stl")
            stlio.write_stl(sp_, sv, sf)
            info.update(period_mm=period, level=round(c, 3), triangles=int(len(sf)))
            # mean wall thickness = volume fraction / (surface area per volume); gyroid area per volume = 3.09 / period
            info["sheet_mm"] = round(0.15 / (3.09 / period), 2)
            args += ["-l", sp_]
            sheet = dict(SHEET)
            if name.endswith("_fast"):          # the sheet's walls at infill speed instead of wall speed
                sheet.update(speed_wall_0=FAST, speed_wall_x=FAST)
            if "_walls" in name:                # concentric walls only, no zig-zag fill inside the band
                sheet.update(wall_line_count=6, infill_sparse_density=0, infill_line_distance=0)
            for k, val in sheet.items():
                args += ["-s", "%s=%s" % (k, eng.fmt(val))]
        gcode = os.path.join(a.out, name + ".gcode")
        # Cura derives the line distance from the pattern; run_engine does the same from these overrides
        if not (a.reuse and os.path.exists(gcode)):
            rc, tail = eng.slice_it(a.cura, a.settings, gcode, args, dict(base, **over))
            if rc != 0:
                res[name] = {"engine_tail": tail}
                print(name, "FAILED", tail, flush=True)
                continue
        info.update(eng.analyse(gcode))
        info["time_min"] = round((eng.gcode_time(gcode) or 0) / 60.0, 1)
        vol, dbox = bench.deposit(gcode, fil_d, None, SIDE)
        info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
        info["squash"], info["side"] = bench_cube.squash(vol), bench_cube.side(vol)
        nx = int(round((dbox[2] - dbox[0]) / PX))
        ny = int(round((dbox[3] - dbox[1]) / PX))
        bond, span = layer_maps(gcode, dbox, (ny, nx), 4 * 0.4 + 0.2)
        info["bond_mm2"] = round(bond, 0)
        info["bond_per_g"] = round(bond / info["weight_g"], 1)
        info["skin_span_mm"] = round(span, 1)
        res[name] = info
        print(name, json.dumps({k: info[k] for k in ("weight_g", "time_min", "squash", "side", "bond_per_g",
                                                         "skin_span_mm")}), flush=True)
        json.dump(res, open(rpath, "w"), indent=1)
    ctl = res.get("cubic_15pc", {})
    for k, info in res.items():
        if "weight_g" in info and "weight_g" in ctl:
            for m in ("weight_g", "time_min", "squash", "side", "bond_per_g"):
                info["rel_" + m] = round(info[m] / ctl[m], 3)
    json.dump(res, open(rpath, "w"), indent=1)


if __name__ == "__main__":
    main()
