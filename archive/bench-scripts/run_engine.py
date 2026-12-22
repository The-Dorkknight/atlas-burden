# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Slice a test part with and without tubes in the REAL CuraEngine and compare the G-code.

Needs an unpacked Cura AppImage (--cura DIR) and the settings that real Cura resolved for a
printer (--settings DIR holding settings_global.json / settings_extruder0.json, written by the
in-Cura self-test with STALIGTIGHTS_DUMP=1).  Prints one JSON table.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "plugin", "Staligtights"))
sys.path.insert(0, HERE)
import core  # noqa: E402
import meshes  # noqa: E402
import stlio  # noqa: E402


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, dict)):
        return json.dumps(v)
    return str(v)


def settings_args(path):
    args = []
    for k, v in json.load(open(path)).items():
        if v is None or k in ("machine_start_gcode", "machine_end_gcode"):
            continue
        args += ["-s", "%s=%s" % (k, fmt(v))]
    return args


PATTERN_MULT = {"grid": 2, "triangles": 3, "trihexagon": 3, "cubic": 3, "cubicsubdiv": 3, "tetrahedral": 2,
                "quarter_cubic": 2, "cross": 1, "cross_3d": 1, "gyroid": 1, "lines": 1, "zigzag": 1,
                "concentric": 1, "lightning": 1.6}


def with_infill_distance(sdir, over):
    """CuraEngine reads infill_line_distance, not the percentage: derive it the way Cura's frontend does."""
    if "infill_sparse_density" not in over or "infill_line_distance" in over:
        return over
    ext = json.load(open(os.path.join(sdir, "settings_extruder0.json")))
    pattern = over.get("infill_pattern", ext.get("infill_pattern", "grid"))
    width = float(over.get("infill_line_width", ext.get("infill_line_width", 0.4)))
    dens = float(over["infill_sparse_density"])
    dist = 0.0 if dens <= 0 else width * 100.0 / dens * PATTERN_MULT.get(pattern, 1)
    return dict(over, infill_line_distance=round(dist, 4))


def slice_it(cura, sdir, out, mesh_args, global_over):
    global_over = with_infill_distance(sdir, global_over)
    loader = [os.path.join(cura, "runtime/default/lib64/ld-linux-x86-64.so.2"),
              "--library-path", "%s:%s/lib" % (cura, cura), os.path.join(cura, "CuraEngine")]
    cmd = loader + ["slice", "-j", os.path.join(cura, "share/cura/resources/definitions/fdmprinter.def.json"),
                    "-j", os.path.join(cura, "share/cura/resources/definitions/fdmextruder.def.json")]
    cmd += settings_args(os.path.join(sdir, "settings_global.json"))
    for k, v in global_over.items():
        cmd += ["-s", "%s=%s" % (k, fmt(v))]
    cmd += ["-e0"] + settings_args(os.path.join(sdir, "settings_extruder0.json"))
    for k, v in global_over.items():
        cmd += ["-s", "%s=%s" % (k, fmt(v))]
    cmd += mesh_args + ["-o", out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=cura)
    return r.returncode, (r.stderr + r.stdout)[-400:]


def _moves(path):
    """Yield (layer, type, z, x0, y0, x1, y1, extruding) for every move in the G-code."""
    layer, kind, z, x, y, e_last, rel = -1, "PREAMBLE", 0.0, 0.0, 0.0, 0.0, False
    for line in open(path):
        if line.startswith(";LAYER:"):
            layer = int(line[7:])
        elif line.startswith(";TYPE:"):
            kind = line[6:].strip()
        elif line.startswith("M82"):
            rel = False
        elif line.startswith("M83"):
            rel = True
        elif line.startswith("G92"):
            m = re.search(r"E(-?[\d.]+)", line)
            e_last = float(m.group(1)) if m else 0.0
        elif line.startswith(("G0", "G1")):
            g = {c: re.search(r"%s(-?[\d.]+)" % c, line) for c in "XYZE"}
            nx_ = float(g["X"].group(1)) if g["X"] else x
            ny_ = float(g["Y"].group(1)) if g["Y"] else y
            if g["Z"]:
                z = float(g["Z"].group(1))
            ext = 0.0
            if g["E"]:
                ev = float(g["E"].group(1))
                ext = ev if rel else ev - e_last
                if not rel:
                    e_last = ev
            moving = bool(g["X"] or g["Y"])
            yield layer, kind, z, x, y, nx_, ny_, (ext if (moving and ext > 1e-6) else 0.0)
            x, y = nx_, ny_


def analyse(path):
    kinds, support_layers, layers = {}, set(), 0
    for layer, kind, z, x0, y0, x1, y1, e in _moves(path):
        layers = max(layers, layer + 1)
        if e:
            kinds[kind] = kinds.get(kind, 0.0) + e
            if kind.startswith("SUPPORT"):
                support_layers.add(layer)
    return {"layers": layers, "total_E_mm": round(sum(kinds.values()), 1),
            "by_type_E_mm": {k: round(v, 1) for k, v in sorted(kinds.items())},
            "support_layers": len(support_layers)}


def void_check(path, tubes, z_target):
    """Look at one layer of the G-code: nothing may be printed inside a tube, walls must ring it."""
    xs, ys, segs = [], [], []
    for layer, kind, z, x0, y0, x1, y1, e in _moves(path):
        if not e:
            continue
        xs.append(x1)
        ys.append(y1)
        if abs(z - z_target) < 0.11:
            segs.append(((x0 + x1) / 2, (y0 + y1) / 2))
    if not xs or not segs:
        return {}
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2   # part is centred on the origin
    seg = np.array(segs) - [cx, cy]
    inside = ring = 0
    for t in tubes:
        if not (t.body[0] + 0.5 < z_target < t.body[1] - 0.5):
            continue
        d = np.hypot(seg[:, 0] - t.x, seg[:, 1] - t.y)
        inside += int((d < t.r - 0.6).sum())
        ring += int(((d >= t.r - 0.3) & (d < t.r + 1.7)).sum())
    return {"layer_z": z_target, "extrusions_inside_tubes": inside, "extrusions_in_wall_rings": ring}


def skeleton_check(path, pockets, z_target, ignore_z=False):
    """One layer of the G-code: nothing printed inside a pocket; walls ring it (count extrusions near the edge)."""
    xs, ys, segs = [], [], []
    for layer, kind, z, x0, y0, x1, y1, e in _moves(path):
        if not e:
            continue
        xs.append(x1)
        ys.append(y1)
        if abs(z - z_target) < 0.11:
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.5))   # a point every 0.5 mm along the line
            for t in (np.arange(n) + 0.5) / n:
                segs.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    if not xs or not segs:
        return {}
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    seg = np.array(segs) - [cx, cy]
    inside = 0
    for k in pockets:
        if not ignore_z and not (k.z0 - 0.05 <= z_target <= k.z1):
            continue
        inside += int(core._in_convex(k.poly, seg[:, 0], seg[:, 1]).sum())
    return {"layer_z": z_target, "extrusions_inside_pockets": inside, "points_on_layer": len(segs)}


def gcode_time(path):
    """CuraEngine's own estimate: the last ;TIME_ELAPSED: line (the ;TIME: header is a placeholder
    when the engine runs from the command line)."""
    last = None
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith(";TIME_ELAPSED:"):
                last = float(line.split(":")[1])
    return last


def fill_between(path, z0, z1):
    """Extruded filament (mm) of FILL moves between two heights: zero means the ribs are walls only."""
    return round(sum(e for layer, kind, z, x0, y0, x1, y1, e in _moves(path) if e and kind == "FILL" and z0 <= z <= z1), 1)


def main_skeleton(a):
    """Plate 60 x 60 x 12 mm: plain settings vs skeletonised, all in the real CuraEngine."""
    v, f = meshes.box(-30, -30, 0, 30, 30, 12)
    stlio.write_stl(os.path.join(a.out, "part.stl"), v, f)
    base = {"top_layers": 4, "bottom_layers": 4, "adhesion_type": "none", "layer_height": 0.2, "support_enable": False}
    rib5 = core.rib_for_walls(5, 0.4)
    variants = [
        ("plain_2walls_15pc", None, dict(base, wall_line_count=2, infill_sparse_density=15)),
        ("plain_5walls_20pc", None, dict(base, wall_line_count=5, infill_sparse_density=20)),
        ("bays_5walls_floor1.5", core.SkelParams(layout="bays", rib=rib5, fillet=2.5), dict(base, wall_line_count=5, infill_sparse_density=20)),
        ("bays_5walls_through", core.SkelParams(layout="bays", rib=rib5, fillet=2.5, floor=0.0), dict(base, wall_line_count=5, infill_sparse_density=20)),
        ("lattice24_5walls_floor1.5", core.SkelParams(layout="lattice", size=24, rib=rib5, fillet=2.0), dict(base, wall_line_count=5, infill_sparse_density=20)),
    ]
    res = {}
    for name, sp, over in variants:
        mesh_args = ["-l", os.path.join(a.out, "part.stl")]
        info = {"settings": {k: over[k] for k in ("wall_line_count", "infill_sparse_density")}}
        plan = None
        if sp:
            plan = core.plan_skeleton(v, f, sp)
            tv, tf = core.pockets_mesh(plan.pockets)
            stlio.write_stl(os.path.join(a.out, name + "_cut.stl"), tv, tf)
            mesh_args += ["-l", os.path.join(a.out, name + "_cut.stl")]
            for k, val in core.MODE_SETTINGS["void"].items():
                mesh_args += ["-s", "%s=%s" % (k, fmt(val))]
            info.update(plan.summary())
        gcode = os.path.join(a.out, name + ".gcode")
        rc, tail = slice_it(a.cura, a.settings, gcode, mesh_args, over)
        info["engine_rc"] = rc
        if rc == 0 and os.path.exists(gcode):
            info.update(analyse(gcode))
            info["engine_time_min"] = round((gcode_time(gcode) or 0) / 60.0, 1)
            info["fill_E_between_z2_and_z11_mm"] = fill_between(gcode, 2.0, 11.0)
            if plan:
                info["floor_layer_z0.8"] = skeleton_check(gcode, plan.pockets, 0.8, ignore_z=True)
                info["layer_z6_inside_pockets"] = skeleton_check(gcode, plan.pockets, 6.0)
        else:
            info["engine_tail"] = tail
        res[name] = info
        print(name, json.dumps(info), flush=True)
    json.dump(res, open(os.path.join(a.out, "engine_report_skeleton.json"), "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cura", required=True)
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--part", default="box", choices=["box", "sphere", "plate"])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.part == "plate":
        return main_skeleton(a)
    if a.part == "box":
        v, f = meshes.box(-20, -20, 0, 20, 20, 30)
    else:
        v, f = meshes.sphere(0, 0, 25, 25)
    stlio.write_stl(os.path.join(a.out, "part.stl"), v, f)
    res = {}
    over = {"support_enable": True, "support_type": "everywhere", "support_angle": 50,
            "infill_sparse_density": 10, "wall_line_count": 2, "top_layers": 4, "bottom_layers": 4,
            "adhesion_type": "none", "layer_height": 0.2}
    # 0.5.0: every tube variant anchored skin to skin with feet; "float_" rows keep the 0.4.0 floating tubes
    variants = [("plain", None, 45.0, {}), ("void", "void", 45.0, {}), ("void_cone60", "void", 60.0, {}),
                ("void_support30", "void", 45.0, {"support_angle": 30}), ("infillmesh", "infill", 45.0, {}),
                ("float_void", "void", 45.0, {}), ("float_infillmesh", "infill", 45.0, {})]
    for name, mode, ang, extra in variants:
        mesh_args = ["-l", os.path.join(a.out, "part.stl")]
        info = {}
        if mode:
            prm = core.Params(cone_angle=ang, anchor=not name.startswith("float_"))
            plan = core.find_tubes(v, f, prm)
            tv, tf = core.tubes_mesh(plan.tubes, 16)
            stlio.write_stl(os.path.join(a.out, name + "_tubes.stl"), tv, tf)
            mesh_args += ["-l", os.path.join(a.out, name + "_tubes.stl")]
            for k, val in core.MODE_SETTINGS[mode].items():
                mesh_args += ["-s", "%s=%s" % (k, fmt(val))]
            if prm.anchor and prm.flare > 0:          # 0.5.0: stalagmite / stalactite feet, as the plug-in adds
                fv, ff = core.anchors_mesh(plan.tubes, prm)
                stlio.write_stl(os.path.join(a.out, name + "_feet.stl"), fv, ff)
                mesh_args += ["-l", os.path.join(a.out, name + "_feet.stl")]
                for k, val in core.ANCHOR_SETTINGS.items():
                    mesh_args += ["-s", "%s=%s" % (k, fmt(val))]
            info = plan.summary()
            info["anchored"] = prm.anchor
        gcode = os.path.join(a.out, name + ".gcode")
        rc, tail = slice_it(a.cura, a.settings, gcode, mesh_args, dict(over, **extra))
        info["engine_rc"] = rc
        if rc == 0 and os.path.exists(gcode):
            info.update(analyse(gcode))
            info["time_min"] = round((gcode_time(gcode) or 0) / 60.0, 1)
            if mode == "void":
                info["layer_check"] = void_check(gcode, plan.tubes, 15.0)
                # just above the bottom skin and just under the top skin: inside the feet, the tube must stay open
                info["foot_checks"] = [void_check(gcode, plan.tubes, z) for z in (2.0, 28.0)]
        else:
            info["engine_tail"] = tail
        res[name] = info
        print(name, json.dumps(info), flush=True)
    json.dump(res, open(os.path.join(a.out, "engine_report.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
