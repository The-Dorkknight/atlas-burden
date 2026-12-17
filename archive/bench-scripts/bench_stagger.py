# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Staggered thick infill bench: thick, wide infill beads whose layer joins sit half-way up a wall layer.

Cura can print infill every second layer at double height (Infill Layer Thickness), but its joins still land on
every other wall join. Here the G-code is post-processed: from the second to the second-last infill layer, each
infill block is moved to the end of its layer and printed half a wall layer higher, so every wall join is crossed
by a solid infill bead and every infill join sits inside a wall bead. The first and last infill layers are left
alone so the infill still meets the bottom and top skins.  Bench G-code only: not checked for printing.

One 40 mm cube, 4 walls, cubic 15 %. Two bases: 0.2 mm layers (infill 0.4 mm) and 0.15 mm layers (infill 0.3 mm,
the more printable pairing for a 0.4 mm nozzle). Scored from the real CuraEngine G-code: weight, time, and
Faded variants ramp the shift up and down over 10 or 4 infill layers, so the first and last infill layers sit at
normal height and no bead differs from the one below by more than shift / N.
`weakest_plane` - for every horizontal plane where beads meet, the area crossed by solid beads plus r x the area
where beads merely touch (r = 0.5, i.e. a layer join assumed half as strong as the plastic), minimum over planes
between 2 mm and 38 mm; bead ends within 0.04 mm of a plane count as meeting there (a crack can step that far),
so a tiny offset does not count as a stagger. That is a layer-splitting proxy, not a test.
Usage: python tests/bench_stagger.py --cura DIR --settings DIR --out DIR
"""
import argparse
import json
import math
import os
import re
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import run_engine as eng  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402

SIDE = 40.0
PX = 0.1
FIL_AREA = math.pi * 0.875 ** 2


def stagger(src, dst, shift, fade=0):
    """Move every FILL block (except in the first and last infill layer) to the end of its layer, `shift` higher.

    With fade = N the shift ramps up over the first N infill layers and back down over the last N, so the first
    and last infill layers are not shifted and every bead differs in height from the one below by only shift / N."""
    layers, cur = [], []
    for line in open(src):
        if line.startswith(";LAYER:") and cur:
            layers.append(cur)
            cur = []
        cur.append(line)
    layers.append(cur)
    fill_layers = [i for i, l in enumerate(layers) if l[0].startswith(";LAYER:") and any(x.startswith(";TYPE:FILL") for x in l)]
    count = len(fill_layers)
    shifts = {}
    for k, i in enumerate(fill_layers):
        if fade:
            shifts[i] = shift * min(k, count - 1 - k, fade) / float(fade)
        elif 0 < k < count - 1:
            shifts[i] = shift
    todo = {i for i, sh in shifts.items() if sh > 1e-9}
    out = []
    for i, lines in enumerate(layers):
        if i not in todo:
            out += lines
            continue
        keep, moved, in_fill, z = [], [], False, None
        for line in lines:
            m = re.match(r"G[01] .*Z(-?[\d.]+)", line)
            if m and z is None:
                z = float(m.group(1))
            if line.startswith(";TYPE:"):
                in_fill = line.startswith(";TYPE:FILL")
            elif line.startswith((";MESH:", ";TIME_ELAPSED")):
                in_fill = False
            (moved if in_fill else keep).append(line)
        if z is None:
            out += lines
            continue
        tail = [l for l in keep if l.startswith(";TIME_ELAPSED")]
        keep = [l for l in keep if not l.startswith(";TIME_ELAPSED")]
        out += keep + ["G0 Z%.4f\n" % (z + shifts[i])] + moved + ["G0 Z%.3f\n" % z] + tail
    open(dst, "w").writelines(out)
    return len(todo)


def beads(gcode, lh, infill_h, box):
    """Rasterised beads grouped by (bottom, top) height: {(zb, zt): bool image}."""
    nx = int(round((box[2] - box[0]) / PX))
    ny = int(round((box[3] - box[1]) / PX))
    groups = defaultdict(list)
    fill_tops = []                               # top of every infill layer so far: a bead sits on the last one
    for layer, kind, z, x0, y0, x1, y1, e in eng._moves(gcode):
        if e <= 0:
            continue
        if kind == "FILL":
            if not fill_tops or abs(fill_tops[-1] - z) > 1e-6:
                if not fill_tops or z > fill_tops[-1]:
                    fill_tops.append(z)
            below = fill_tops[-2] if len(fill_tops) > 1 else z - infill_h
            h = max(lh, z - below)
        else:
            h = lh if layer > 0 else z
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 1e-6:
            continue
        w = min(1.2, max(0.2, e * FIL_AREA / (length * h)))
        groups[(round(z - h, 3), round(z, 3))].append((x0, y0, x1, y1, w))
    masks = {}
    for key, segs in groups.items():
        img = Image.new("1", (nx, ny), 0)
        d = ImageDraw.Draw(img)
        for x0, y0, x1, y1, w in segs:
            d.line([((x0 - box[0]) / PX, (y0 - box[1]) / PX), ((x1 - box[0]) / PX, (y1 - box[1]) / PX)],
                   fill=1, width=max(1, int(round(w / PX))))
        masks[key] = np.array(img, dtype=bool)
    return masks


TOL = 0.04 + 1e-6   # a crack can step between joins closer than this: they count as one plane


def planes(masks, lo, hi, r=0.5, tol=TOL):
    """Strength proxy per bead boundary plane: solid area crossing it + r x area touching across it.
    Bead ends within `tol` of the plane count as touching it, not as crossing it."""
    keys = list(masks)
    zs = sorted({k[0] for k in keys} | {k[1] for k in keys})
    shape = next(iter(masks.values())).shape
    out = []
    for z in zs:
        if not lo <= z <= hi:
            continue
        bulk = np.zeros(shape, bool)
        below = np.zeros(shape, bool)
        above = np.zeros(shape, bool)
        for (zb, zt), m in masks.items():
            if zb < z - tol and zt > z + tol:
                bulk |= m
            elif abs(zt - z) <= tol:
                below |= m
            elif abs(zb - z) <= tol:
                above |= m
        touch = below & above & ~bulk
        out.append((z, float(bulk.sum()) * PX * PX, float(touch.sum()) * PX * PX))
    s = [(z, b + r * t) for z, b, t in out]
    return s, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    v, f = meshes.box(-SIDE / 2, -SIDE / 2, 0, SIDE / 2, SIDE / 2, SIDE)
    part = os.path.join(a.out, "cube40.stl")
    stlio.write_stl(part, v, f)

    def base(lh):
        n = int(round(0.8 / lh))
        return {"layer_height": lh, "top_layers": n, "bottom_layers": n, "adhesion_type": "none", "support_enable": False,
                "wall_line_count": 4, "infill_sparse_density": 15, "infill_pattern": "cubic", "relative_extrusion": True}
    rows = [  # name, layer height, extra settings, infill bead height, stagger shift
        ("c20_control", 0.2, {}, 0.2, 0),
        ("c20_thick04", 0.2, {"infill_sparse_thickness": 0.4}, 0.4, 0),
        ("c20_thick04_stagger", 0.2, {"infill_sparse_thickness": 0.4}, 0.4, 0.1),
        ("c20_wide08_thick04", 0.2, {"infill_sparse_thickness": 0.4, "infill_line_width": 0.8}, 0.4, 0),
        ("c20_wide08_thick04_stagger", 0.2, {"infill_sparse_thickness": 0.4, "infill_line_width": 0.8}, 0.4, 0.1),
        ("c20_x2_thick04_stagger", 0.2, {"infill_sparse_thickness": 0.4, "infill_multiplier": 2,
                                         "infill_sparse_density": 7.5}, 0.4, 0.1),
        ("c15_control", 0.15, {}, 0.15, 0),
        ("c15_wide08_thick03", 0.15, {"infill_sparse_thickness": 0.3, "infill_line_width": 0.8}, 0.3, 0),
        ("c15_wide08_thick03_stagger", 0.15, {"infill_sparse_thickness": 0.3, "infill_line_width": 0.8}, 0.3, 0.075),
        ("c15_wide08_thick03_fade10", 0.15, {"infill_sparse_thickness": 0.3, "infill_line_width": 0.8}, 0.3, 0.075, 10),
        ("c20_wide08_thick04_fade10", 0.2, {"infill_sparse_thickness": 0.4, "infill_line_width": 0.8}, 0.4, 0.1, 10),
        ("c15_wide08_thick03_fade4", 0.15, {"infill_sparse_thickness": 0.3, "infill_line_width": 0.8}, 0.3, 0.075, 4),
        ("c20_wide08_thick04_fade4", 0.2, {"infill_sparse_thickness": 0.4, "infill_line_width": 0.8}, 0.4, 0.1, 4),
    ]
    res = {}
    fil_d = 1.75
    for row in rows:
        name, lh, extra, ih, shift = row[:5]
        fade = row[5] if len(row) > 5 else 0
        raw = os.path.join(a.out, name + "_raw.gcode")
        gcode = os.path.join(a.out, name + ".gcode")
        if not (a.reuse and os.path.exists(raw)):
            rc, tail = eng.slice_it(a.cura, a.settings, raw, ["-l", part], dict(base(lh), **extra))
            if rc != 0:
                res[name] = {"engine_tail": tail}
                print(name, "FAILED", tail, flush=True)
                continue
        info = {"layer_height": lh, "infill_bead_height": ih, "stagger_mm": shift, "fade_layers": fade}
        if shift:
            info["staggered_layers"] = stagger(raw, gcode, shift, fade)
        else:
            gcode = raw
        info["time_min"] = round((eng.gcode_time(raw) or 0) / 60.0, 1)
        vol, box = bench.deposit(gcode, fil_d, None, SIDE)
        info["weight_g"] = round(float(vol.sum()) * bench.PLA_G_PER_MM3, 2)
        masks = beads(gcode, lh, ih, box)
        for r in (0.5, 0.3):
            s, detail = planes(masks, 2.0, SIDE - 2.0, r)
            weakest = min(s, key=lambda t: t[1])
            info["weakest_plane_r%g" % r] = round(weakest[1], 1)
            info["weakest_z_r%g" % r] = weakest[0]
            info["mean_plane_r%g" % r] = round(sum(x[1] for x in s) / len(s), 1)
            mid, _d = planes(masks, 6.0, SIDE - 6.0, r)          # middle only: away from any fade ramp
            info["weakest_mid_r%g" % r] = round(min(x[1] for x in mid), 1)
        heights = sorted({round(k[1] - k[0], 3) for k in masks})
        info["bead_heights_mm"] = heights[:12]
        info["planes_with_infill_crossing_pct"] = round(100.0 * sum(1 for z, b, t in detail if b > 50) / len(detail), 1)
        res[name] = info
        print(name, json.dumps({k: info[k] for k in ("weight_g", "time_min", "weakest_plane_r0.5", "mean_plane_r0.5",
                                                         "planes_with_infill_crossing_pct")}), flush=True)
        json.dump(res, open(os.path.join(a.out, "bench_stagger.json"), "w"), indent=1)
    for name, info in res.items():
        ctl = res.get("c20_control" if info.get("layer_height") == 0.2 else "c15_control", {})
        if "weight_g" in info and "weight_g" in ctl:
            for m in ("weight_g", "time_min", "weakest_plane_r0.5", "weakest_plane_r0.3", "mean_plane_r0.5",
                      "weakest_mid_r0.5", "weakest_mid_r0.3"):
                info["rel_" + m] = round(info[m] / ctl[m], 3)
            info["per_g_weakest_r0.5"] = round(info["rel_weakest_plane_r0.5"] / info["rel_weight_g"], 3)
    json.dump(res, open(os.path.join(a.out, "bench_stagger.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
