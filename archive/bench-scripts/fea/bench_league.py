# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""League table: every inside in ONE box against ONE control, scored by a stress solve instead of counting plastic.

Control: 40 x 40 x 30 mm box, 2 walls, 4 top/bottom layers, 0.2 mm layers, 15 % cubic.  Reference: the same at 20 %.
Usage: python bench_league.py --cura DIR --settings DIR --out DIR [--only a,b] [--slice-only]"""
import argparse, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import run_engine as eng, core, meshes, stlio, fea, bench_infills as bi, bench_gyroid as bg  # noqa: E402

SX, SY, SZ, SKIN = 40.0, 40.0, 30.0, 0.8
VOID = core.MODE_SETTINGS["void"]


def solid(walls, inner=None):
    """Infill mesh: `walls` walls, then solid (inner=None) or `inner` % cubic inside."""
    s = {"infill_mesh": True, "infill_mesh_order": 1, "wall_line_count": walls, "top_layers": 0, "bottom_layers": 0}
    if inner is None:
        s.update(infill_sparse_density=100, infill_pattern="lines", infill_line_distance=0.4)
    elif inner == 0:
        s.update(infill_sparse_density=0, infill_line_distance=0)
    else:
        s.update(infill_sparse_density=inner, infill_pattern="cubic", infill_line_distance=round(120.0 / inner, 3))
    return s


def tube_xy(spacing=9.0):
    v, f = meshes.box(-SX / 2, -SY / 2, 0, SX / 2, SY / 2, SZ)
    return [(t.x, t.y) for t in core.find_tubes(v, f, core.Params(spacing=spacing)).tubes]


def shift(m, x, y):
    return m[0] + np.array([x, y, 0.0]), m[1]


def rod(r, flare=2.0, rise=2.0):
    a, b = SKIN, SZ - SKIN
    if flare <= 0:
        return bi.revolve([(0, a - .4), (r, a - .4), (r, b + .4), (0, b + .4)], 32)
    return bi.revolve([(0, a - .4), (r + flare, a - .4), (r + flare, a), (r, a + rise), (r, b - rise), (r + flare, b),
                       (r + flare, b + .4), (0, b + .4)], 32)


def rods(r, flare=2.0, rise=2.0, spacing=9.0):
    return meshes.merge(*[shift(rod(r, flare, rise), x, y) for x, y in tube_xy(spacing)])


def plates(segs, t):
    """Vertical plates `t` thick along 2-D segments, skin to skin."""
    out = []
    for x0, y0, x1, y1 in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        v, f = meshes.box(-t / 2, -t / 2, SKIN - .2, L + t / 2, t / 2, SZ - SKIN + .2)
        c, s = (x1 - x0) / L, (y1 - y0) / L
        out.append((np.column_stack([x0 + v[:, 0] * c - v[:, 1] * s, y0 + v[:, 0] * s + v[:, 1] * c, v[:, 2]]), f))
    return meshes.merge(*out)


def ribs(n):
    p = [-20 + 40 * (i + 1) / (n + 1) for i in range(n)]
    return [(q, -20, q, 20) for q in p] + [(-20, q, 20, q) for q in p]


def hexes(a):
    """Honeycomb cell edges, side a, clipped to the box."""
    segs = set()
    for i in range(-8, 9):
        for j in range(-8, 9):
            cx, cy = 1.5 * a * i, math.sqrt(3) * a * (j + (i % 2) / 2)
            p = [(cx + a * math.cos(math.pi * k / 3), cy + a * math.sin(math.pi * k / 3)) for k in range(6)]
            for k in range(6):
                q = sorted([tuple(round(c, 4) for c in p[k]), tuple(round(c, 4) for c in p[(k + 1) % 6])])
                segs.add((*q[0], *q[1]))
    out = []
    for x0, y0, x1, y1 in sorted(segs):
        t0, t1 = 0.0, 1.0
        for p, d in ((x0, x1 - x0), (y0, y1 - y0)):
            if abs(d) < 1e-9:
                if abs(p) > 20:
                    t1 = -1
                continue
            a_, b_ = sorted(((-20 - p) / d, (20 - p) / d))
            t0, t1 = max(t0, a_), min(t1, b_)
        if t1 - t0 > 0.05:
            out.append((x0 + t0 * (x1 - x0), y0 + t0 * (y1 - y0), x0 + t1 * (x1 - x0), y0 + t1 * (y1 - y0)))
    return out


def slabs(zs, t=0.8):
    return meshes.merge(*[meshes.box(-20, -20, z - t / 2, 20, 20, z + t / 2) for z in zs])


def bars():
    out = []
    for k, z in enumerate((6.0, 14.0, 22.0)):
        for o in (-10.0, 0.0, 10.0):
            out.append(meshes.box(-20, o - 1.5, z, 20, o + 1.5, z + 2) if k % 2 == 0 else
                       meshes.box(o - 1.5, -20, z, o + 1.5, 20, z + 2))
    return meshes.merge(*out)


def fillets(R, where="all", step=0.4):
    """Solid concave fillets in the corners of the space behind the walls (0.8 mm) and skins (0.8 mm).
    where: 'upright' = the 4 upright edges, 'all' = all 12 edges and 8 corners, 'corners' = only where 3 faces meet,
    'gusset' = a flat triangular cut across each 3-way corner."""
    from skimage.measure import marching_cubes
    b = np.array([SX / 2 - .8, SY / 2 - .8, SZ / 2 - SKIN])
    ax = [np.arange(-c - .8, c + .8 + step / 2, step) for c in b]
    g = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
    q = np.abs(g) - (b - R)
    if where == "upright":
        q[..., 2] = -1
    d = np.linalg.norm(np.maximum(q, 0), axis=-1) - R          # > 0 outside the rounded inner space = fillet
    if where == "corners":
        d = np.minimum(d, q.min(axis=-1))
    if where == "gusset":                                      # flat cut across each 3-way corner, legs R long
        d = (R - (b - np.abs(g)).sum(axis=-1)) / math.sqrt(3)
    over = (np.abs(g) - (b + .4)).max(axis=-1)                 # run 0.4 mm into the walls and skins
    f = np.pad(np.minimum(d, -over), 1, constant_values=-1.0)
    v, t, _, _ = marching_cubes(f, 0.0, spacing=(step,) * 3)
    v = v + np.array([a[0] - step for a in ax]) + np.array([0, 0, SZ / 2])
    tri = v[t]
    if np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() < 0:
        t = t[:, ::-1]
    return v, t.copy()


def sphere():
    keep = bi.SIDE, bi.R, bi.CZ
    bi.R, bi.CZ, bi.SIDE = 10.0, 15.0, SZ
    v, t = bi.void_mesh("sphere_tower"), bi.anchor_tower()
    bi.SIDE = SX
    s = bi.spokes()
    bi.SIDE, bi.R, bi.CZ = keep
    return [(v, VOID), (t, solid(0)), (s, solid(0))]


def old_tubes(anchor):
    v, f = meshes.box(-20, -20, 0, 20, 20, SZ)
    p = core.Params(anchor=anchor, skin_mm=SKIN, wall_mm=0.8)
    t = core.find_tubes(v, f, p).tubes
    out = [(core.tubes_mesh(t, 16), VOID)]
    return out + ([(core.anchors_mesh(t, p), dict(core.ANCHOR_SETTINGS))] if anchor else [])


def variants():
    c = lambda d, w=2, **k: dict({"infill_sparse_density": d, "wall_line_count": w}, **k)  # noqa: E731
    r = lambda n: 0.1 + 0.4 * n                                                        # noqa: E731  0.2 mm void, n walls
    V = [("cubic15", "CONTROL: cubic 15 %", c(15), []), ("cubic20", "Cubic 20 %", c(20), []),
         ("cubic10", "Cubic 10 %", c(10), []), ("cubic25", "Cubic 25 %", c(25), []), ("cubic30", "Cubic 30 %", c(30), []),
         ("cubic40", "Cubic 40 %", c(40), []),
         ("walls3", "3 outer walls", c(15, 3), []), ("walls4", "4 outer walls", c(15, 4), []),
         ("walls3_10", "3 outer walls, 10 % infill", c(10, 3), []), ("walls4_10", "4 outer walls, 10 % infill", c(10, 4), []),
         ("float3", "3 mm tubes, floating (0.4.0)", c(15), old_tubes(False)),
         ("anch3", "3 mm tubes, 2 walls, feet (0.5.1)", c(15), old_tubes(True)),
         ("rod2", "0.2 mm void, 2 walls, feet", c(15), [(rods(r(2)), solid(2))]),
         ("rod3", "0.2 mm void, 3 walls, feet", c(15), [(rods(r(3)), solid(3))]),
         ("rod4", "0.2 mm void, 4 walls, feet", c(15), [(rods(r(4)), solid(4))]),
         ("rod6", "0.2 mm void, 6 walls, feet", c(15), [(rods(r(6)), solid(6))]),
         ("rod4_nofeet", "0.2 mm void, 4 walls, no feet", c(15), [(rods(r(4), 0), solid(4))]),
         ("rod4_long", "0.2 mm void, 4 walls, long 8 mm taper", c(15), [(rods(r(4), 2.0, 8.0), solid(4))]),
         ("rod4_10", "0.2 mm void, 4 walls, feet, 10 % infill", c(10), [(rods(r(4)), solid(4))]),
         ("grid", "Grid (upright walls)", c(15, infill_pattern="grid"), []),
         ("triangles", "Triangles (upright walls)", c(15, infill_pattern="triangles"), []),
         ("trihex", "Tri-hexagon (upright walls)", c(15, infill_pattern="trihexagon"), []),
         ("gyroid", "Gyroid", c(15, infill_pattern="gyroid"), []), ("octet", "Octet", c(15, infill_pattern="tetrahedral"), []),
         ("quarter", "Quarter cubic", c(15, infill_pattern="quarter_cubic"), []),
         ("cubic_x2", "Cubic, doubled lines", c(15, infill_multiplier=2, infill_line_distance=16.0), []),
         ("tri_x2", "Triangles, doubled lines", c(15, infill_pattern="triangles", infill_multiplier=2, infill_line_distance=16.0), []),
         ("ribs2", "Upright ribs 2 x 2, 10 % infill", c(10), [(plates(ribs(2), .8), solid(1))]),
         ("ribs3", "Upright ribs 3 x 3, 10 % infill", c(10), [(plates(ribs(3), .8), solid(1))]),
         ("hex8", "Honeycomb 8 mm side, 10 % infill", c(10), [(plates(hexes(8), .8), solid(1))]),
         ("hex6_5", "Honeycomb 6 mm side, 5 % infill", c(5), [(plates(hexes(6), .8), solid(1))]),
         ("column", "20 mm ring column, 4 walls", c(15), [(rod(10.0, 0), solid(4, 15))]),
         ("tiers", "3 tiers (two 0.8 mm slabs)", c(15), [(slabs((10.4, 20.0)), solid(0))]),
         ("tgyroid", "Thick gyroid, 20 mm cells", c(0), "gyroid"),
         ("sphere", "Hollow sphere, tethered", c(15), sphere()),
         ("rebar", "Rebar bars, wall to wall", c(15), [(bars(), solid(0))])]
    tri = {"infill_pattern": "triangles"}
    V += [("tri20", "Triangles 20 %", c(20, **tri), []), ("tri10_w3", "Triangles 10 % + 3 outer walls", c(10, 3, **tri), []),
          ("tri10_w4", "Triangles 10 % + 4 outer walls", c(10, 4, **tri), []),
          ("tri15_w3", "Triangles 15 % + 3 outer walls", c(15, 3, **tri), []),
          ("tri15_w4", "Triangles 15 % + 4 outer walls", c(15, 4, **tri), []),
          ("tri10_w4_t", "Triangles 10 % + 4 walls + 1 slab", c(10, 4, **tri), [(slabs((15.2,)), solid(0))]),
          ("tri10_rod4", "Triangles 10 % + 0.2 void rods, 4 walls", c(10, **tri), [(rods(r(4), 0), solid(4))])]
    F = lambda *a: [(fillets(*a), solid(0))]                                            # noqa: E731
    V += [("fil_up5", "Upright edge fillets, 5 mm", c(15), F(5.0, "upright")),
          ("fil_all3", "Fillets on every edge, 3 mm", c(15), F(3.0)), ("fil_all5", "Fillets on every edge, 5 mm", c(15), F(5.0)),
          ("fil_cor6", "Corner blobs only, 6 mm", c(15), F(6.0, "corners")),
          ("fil_cor10", "Corner blobs only, 10 mm", c(15), F(10.0, "corners")),
          ("gus8", "Corner gussets, 8 mm legs", c(15), F(8.0, "gusset")),
          ("gus12", "Corner gussets, 12 mm legs", c(15), F(12.0, "gusset")),
          ("fil_all5_10", "Fillets on every edge, 5 mm, 10 % infill", c(10), F(5.0)),
          ("shell", "Empty shell", c(0), []), ("shell_all5", "Empty shell + 5 mm fillets on every edge", c(0), F(5.0)),
          ("tri15_all3", "Triangles 15 % + 3 mm fillets on every edge", c(15, **tri), F(3.0))]
    return V


CASES = ("z", "x", "shear")


def main():
    ap = argparse.ArgumentParser()
    for k in ("cura", "settings", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--slice-only", action="store_true")
    ap.add_argument("--cases", default="z,x,shear")
    ap.add_argument("--fine", action="store_true", help="0.2 mm blocks (slow) instead of 0.4 mm")
    ap.add_argument("--buckle", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    part = os.path.join(a.out, "part.stl")
    stlio.write_stl(part, *meshes.box(-20, -20, 0, 20, 20, SZ))
    base = {"top_layers": 4, "bottom_layers": 4, "adhesion_type": "none", "layer_height": 0.2, "support_enable": False,
            "infill_pattern": "cubic"}
    rp = os.path.join(a.out, "league.json")
    res = json.load(open(rp)) if os.path.exists(rp) else {}
    for name, title, over, mods in variants():
        if a.only and name not in a.only.split(","):
            continue
        g = os.path.join(a.out, name + ".gcode")
        if not os.path.exists(g):
            args = ["-l", part]
            if mods == "gyroid":
                v, f, _ = bg.gyroid_sheet(20.0, 0.13, lo=(-20, -20, 0), hi=(20, 20, SZ))
                mods = [((v, f), dict(bg.SHEET))]
            for i, (m, s) in enumerate(mods):
                p = os.path.join(a.out, "%s_%d.stl" % (name, i))
                stlio.write_stl(p, np.asarray(m[0]), np.asarray(m[1]))
                args += ["-l", p]
                for k, val in s.items():
                    args += ["-s", "%s=%s" % (k, eng.fmt(val))]
            rc, tail = eng.slice_it(a.cura, a.settings, g, args, dict(base, **over))
            if rc:
                print(name, "SLICE FAILED", tail)
                continue
        i = res.setdefault(name, {})
        i["title"] = title
        rho, vol = fea.voxelise(g, (SX, SY, SZ))
        i.update(weight_g=round(vol * 1.24e-3, 2), time_min=round(eng.gcode_time(g) / 60, 1),
                 raster_ratio=round(float(rho.sum()) * .008 / vol, 3))
        np.save(os.path.join(a.out, name + ".npy"), rho)
        if not a.slice_only:
            r, h = (rho, 0.2) if a.fine else (fea.coarsen(rho), 0.4)
            for c in a.cases.split(","):
                t0 = time.time()
                o = fea.analyse(r, h, c, buckle=a.buckle if c == "z" else 0, tol=1e-4)
                m = o.pop("mode", None)
                if m is not None:                    # where the buckle sits: outer walls or inside
                    e = (m ** 2).sum(axis=3)
                    w = int(round(0.8 / h)) + 1
                    o["mode_inside"] = round(float(e[:, w:-w, w:-w].sum() / e.sum()), 2)
                key = c + ("_fine" if a.fine else "")
                i[key] = {k: (round(x, 5) if isinstance(x, float) else x) for k, x in o.items()}
                i[key]["s"] = round(time.time() - t0)
        print(name, json.dumps({k: v for k, v in i.items() if k != "title"}), flush=True)
        json.dump(res, open(rp, "w"), indent=1)


if __name__ == "__main__":
    main()
