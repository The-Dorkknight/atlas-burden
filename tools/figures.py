# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Redraw every chart in the paper from the raw bench data in archive/bench/*.json.
Usage: python tools/figures.py   (writes docs/images/fig-*.svg)"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "archive", "bench")
OUT = os.path.join(ROOT, "docs", "images")
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2 = "#191919", "#666666"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#999999", "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "svg.fonttype": "none", "svg.hashsalt": "atlas", "font.family": "DejaVu Sans"})


def load(name):
    return json.load(open(os.path.join(DATA, name)))


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#eeeeee", lw=0.8)
    ax.set_axisbelow(True)


OLD = ("fig-map.svg", "fig-plate.svg", "fig-cubes.svg", "fig-infills.svg", "fig-rebar.svg", "fig-anchor.svg")


def save(fig, name):
    fig.tight_layout()
    if name in OLD:                 # charts of the withdrawn plastic-counting scores must never pass as current
        fig.subplots_adjust(top=0.86)
        fig.text(0.5, 0.955, "WRONG: old score, withdrawn. Do not use the strength figures.", ha="center", va="center",
                 fontsize=10.5, fontweight="bold", color="white",
                 bbox=dict(facecolor="#c62828", edgecolor="none", boxstyle="round,pad=0.45"))
    fig.savefig(os.path.join(OUT, name), format="svg", metadata={"Date": None})
    plt.close(fig)
    print("wrote", name)


def points():
    """(study, label, time %, stiffness per gram %, weight %) for every variant against its own control."""
    pts = []
    plate = load("bench_report.json")["exp1"]
    for k, v in plate.items():
        if k.startswith("control") or "rel_time_min" not in v:
            continue
        pg = (v["per_gram_flat"] + v["per_gram_rack"] + v["per_gram_bend"]) / 3
        pts.append(("Plate skeletons", k, v["rel_time_min"], pg, v["rel_weight_g"]))
    for f, study in (("bench_cube.json", "Shells and pillars"), ("bench_tiers.json", "Tiered columns")):
        for k, v in load(f).items():
            if "control" in k or "rel_time_min" not in v or (f == "bench_cube.json" and not k.startswith("h40")):
                continue
            if f == "bench_tiers.json" and k in ("shell_0pc", "round8_solid_t1"):   # same as the cube bench rows
                continue
            pts.append((study, k, v["rel_time_min"], v["rel_squash"] / v["rel_weight_g"], v["rel_weight_g"]))
    for k, v in load("bench_gyroid.json").items():
        if k == "cubic_15pc" or "rel_time_min" not in v:
            continue
        pts.append(("Thick gyroid", k, v["rel_time_min"], v["rel_squash"] / v["rel_weight_g"], v["rel_weight_g"]))
    for k, v in load("bench_infills.json").items():
        if k == "cubic_15pc" or "rel_time_min" not in v:
            continue
        study = "Voids (sphere)" if "void" in k else "Patterns and settings"
        pts.append((study, k, v["rel_time_min"], v["per_g_squash"], v["rel_weight_g"]))
    for k, v in load("bench_rebar.json").items():
        if k.startswith("control") or "rel_time_min" not in v:
            continue
        pts.append(("Rebar", k, v["rel_time_min"], v["per_g_bend_x"], v["rel_weight_g"]))
    return pts


def fig_map():
    pts = points()
    studies = list(dict.fromkeys(p[0] for p in pts))
    fig, ax = plt.subplots(figsize=(7.4, 4.6), dpi=100)
    ax.axvline(100, color="#bbbbbb", lw=1, ls="--")
    ax.axhline(100, color="#bbbbbb", lw=1, ls="--")
    ax.fill_between([60, 100], 100, 125, color="#e9f7ef", zorder=0)
    ax.text(62, 121, "faster AND stiffer per gram", color="#006c10", fontsize=8)
    for i, s in enumerate(studies):
        xs = [p[2] * 100 for p in pts if p[0] == s]
        ys = [p[3] * 100 for p in pts if p[0] == s]
        ax.scatter(xs, ys, s=46, color=C[i], edgecolor="white", linewidth=1.5, label=s, zorder=3)
    ax.scatter([100], [100], s=70, marker="D", color=INK, zorder=4, label="Each study's control")
    notes = {"cubic_thick04": ("0.4 mm infill layers", (16, -40)), "fast_x2_thick04": ("fast strong infill", (-30, 14)),
             "bays_4w_through": ("triangles cut through", (6, -10)), "lattice16_5w_noinfill": ("16 mm lattice, no infill", (-60, 10)),
             "sphere_void_tower": ("hollow sphere + tower", (4, 14)), "rebar3_cubic15": ("recessed rebar", (4, -14)),
             "lightning_15pc": ("lightning", (6, -10)), "shell_0pc": ("empty shell", (-4, 12))}
    for p in pts:
        if p[1] in notes or (p[0] == "Shells and pillars" and p[1] == "h40_shell_0pc"):
            text, off = notes.get(p[1], notes["shell_0pc"])
            ax.annotate(text, (p[2] * 100, p[3] * 100), xytext=off, textcoords="offset points", fontsize=7.5,
                        color=INK, arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6))
    ax.set_xlim(60, 175)
    ax.set_ylim(40, 125)
    ax.set_xlabel("Print time, % of that study's control")
    ax.set_ylabel("Stiffness per gram, % of control (proxy)")
    ax.legend(frameon=False, fontsize=7.5, loc="lower right", ncol=2)
    tidy(ax)
    save(fig, "fig-map.svg")


def fig_bond():
    rows = []
    for f, ctl, pick in (("bench_gyroid.json", "cubic_15pc", ["gyroid_15pc", "thick_gyroid_p20_fast", "thick_gyroid_p30_fast"]),
                         ("bench_infills.json", "cubic_15pc", ["cubic_x2", "cubic_x3", "gyroid_x2"]),
                         ("bench_rebar.json", "control_cubic15", ["rebar3_infillmesh_cubic15", "rebar3_cubic15", "fast_x2_thick04"])):
        d = load(f)
        for k in pick:
            rows.append((k, d[k]["rel_time_min"] * 100, d[k]["rel_bond_per_g"] * 100))
    names = {"gyroid_15pc": "Gyroid 15 %, single line", "thick_gyroid_p20_fast": "Thick gyroid, 20 mm cells",
             "thick_gyroid_p30_fast": "Thick gyroid, 30 mm cells", "cubic_x2": "Cubic, lines doubled",
             "cubic_x3": "Cubic, lines tripled", "gyroid_x2": "Gyroid, lines doubled",
             "rebar3_infillmesh_cubic15": "Plain solid bars", "rebar3_cubic15": "Recessed bars",
             "fast_x2_thick04": "Fast strong infill"}
    fig, ax = plt.subplots(figsize=(7.4, 3.8), dpi=100)
    y = list(range(len(rows)))[::-1]
    ax.barh(y, [r[2] - 100 for r in rows], left=100, height=0.6, color=C[2])
    for yy, r in zip(y, rows):
        ax.text(r[2] + 1, yy, "+%d %%  (time %+d %%)" % (round(r[2] - 100), round(r[1] - 100)), va="center",
                fontsize=7.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([names[r[0]] for r in rows], fontsize=8)
    ax.axvline(100, color=INK2, lw=1)
    ax.set_xlim(95, 170)
    ax.set_xlabel("Layer-to-layer contact per gram, % of cubic 15 % (from the G-code)")
    tidy(ax)
    ax.grid(axis="x", color="#eeeeee")
    ax.grid(axis="y", visible=False)
    save(fig, "fig-bond.svg")


def bars(name, rows, metrics, title_y, fname, ylim=(0, 175)):
    fig, ax = plt.subplots(figsize=(7.4, 3.6), dpi=100)
    w = 0.8 / len(metrics)
    for j, (key, lab) in enumerate(metrics):
        xs = [i + (j - (len(metrics) - 1) / 2) * w for i in range(len(rows))]
        vals = [r[1][key] * 100 for r in rows]
        ax.bar(xs, vals, w * 0.92, color=C[j], label=lab)
        for x, v in zip(xs, vals):
            ax.text(x, v + 2, "%d" % round(v), ha="center", fontsize=7, color=INK)
    ax.axhline(100, color=INK2, lw=1, ls="--")
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=7.5)
    ax.set_ylim(*ylim)
    ax.set_ylabel(title_y)
    ax.legend(frameon=False, ncol=len(metrics), fontsize=8, loc="upper left")
    tidy(ax)
    save(fig, fname)


def fig_cubes():
    t = load("bench_tiers.json")
    for k, v in t.items():
        v["sq_g"] = v["rel_squash"] / v["rel_weight_g"]
    rows = [("Empty shell", t["shell_0pc"]), ("8 mm round\ncolumn", t["round8_solid_t1"]),
            ("20 mm column,\nsolid", t["col25_solid_t1"]), ("20 mm ring,\n1 tier", t["col25_ring_t1"]),
            ("20 mm ring,\n3 tiers", t["col25_ring_t3"])]
    bars("tiers", rows, [("rel_weight_g", "Weight"), ("rel_time_min", "Time"), ("sq_g", "Squash stiffness per g")],
         "% of 15 % infill control", "fig-cubes.svg")


def fig_infills():
    d = load("bench_infills.json")
    rows = [("Gyroid", d["gyroid_15pc"]), ("Cubic\nsubdivision", d["cubicsubdiv_15pc"]), ("Lightning", d["lightning_15pc"]),
            ("Lines\ndoubled", d["cubic_x2"]), ("0.4 mm infill\nlayers", d["cubic_thick04"]),
            ("Doubled +\n0.4 mm", d["cubic_x2_thick04"]), ("Hollow\nsphere", d["sphere_void"]),
            ("Sphere +\ntower", d["sphere_void_tower"]), ("Sphere, tower\nto the skins", d["sphere_void_tower_anchored"])]
    bars("infills", rows, [("rel_weight_g", "Weight"), ("rel_time_min", "Time"), ("per_g_squash", "Squash stiffness per g")],
         "% of cubic 15 % control", "fig-infills.svg", (0, 150))


def fig_plate():
    d = load("bench_report.json")["exp1"]
    rows = [("Big triangles,\nfloor", d["bays_4w_floor"]), ("Big triangles,\nthrough", d["bays_4w_through"]),
            ("24 mm lattice,\nfloor", d["lattice24_4w_floor"]), ("24 mm lattice,\nno infill", d["lattice24_5w_noinfill"]),
            ("16 mm lattice,\nno infill", d["lattice16_5w_noinfill"])]
    bars("plate", rows, [("rel_weight_g", "Weight"), ("rel_time_min", "Time"), ("rel_rack", "Racking stiffness")],
         "% of 4 wall / 15 % control", "fig-plate.svg", (0, 190))


def fig_rebar():
    d = load("bench_rebar.json")
    rows = [("3 recessed bars", d["rebar3_cubic15"]), ("2 recessed bars", d["rebar2_cubic15"]),
            ("3 plain bars", d["rebar3_infillmesh_cubic15"]), ("Fast strong infill", d["fast_x2_thick04"]),
            ("Recessed bars +\nfast infill", d["rebar3_fast"])]
    bars("rebar", rows, [("rel_weight_g", "Weight"), ("rel_time_min", "Time"), ("per_g_bend_x", "Beam bending per g")],
         "% of cubic 15 % control", "fig-rebar.svg", (0, 160))


def fig_stagger():
    d = load("bench_stagger.json")
    rows = [("Thick 0.4 mm\ninfill", d["c20_thick04"]), ("Thick, staggered", d["c20_thick04_stagger"]),
            ("Wide 0.8 x 0.4,\nnot staggered", d["c20_wide08_thick04"]), ("Wide 0.8 x 0.4,\nstaggered", d["c20_wide08_thick04_stagger"]),
            ("Doubled lines,\nstaggered", d["c20_x2_thick04_stagger"]), ("Wide 0.8 x 0.3\n(0.15 layers)", d["c15_wide08_thick03"]),
            ("Wide 0.8 x 0.3,\nstaggered", d["c15_wide08_thick03_stagger"]),
            ("Wide 0.8 x 0.3,\nfaded (4 layers)", d["c15_wide08_thick03_fade4"])]
    bars("stagger", rows, [("rel_weight_g", "Weight"), ("rel_time_min", "Time (engine estimate)"),
                           ("rel_weakest_plane_r0.5", "Weakest layer plane")],
         "% of the same-layer-height control", "fig-stagger.svg", (0, 190))


def fig_anchor():
    d = load("bench_anchor_box.json")
    rows = [("Floating tubes\n(0.4.0)", d["floating"]), ("Anchored\ntubes", d["anchored"]),
            ("Anchored +\n2 mm feet", d["anchored_flare"]), ("Plain 20 %\n(same weight)", d["plain_20pc"])]
    bars("anchor", rows, [("rel_weight_g", "Weight"), ("rel_time_min", "Time"),
                          ("per_gram_weakest_core_mm2", "Weakest core layer per g")],
         "% of plain 10 % infill", "fig-anchor.svg", (0, 215))


def fig_anchor_sketch():
    """Side section of one tube: floating (0.4.0) against anchored with flared feet (0.5.0)."""
    from matplotlib.patches import Polygon, Rectangle
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.4), dpi=100)
    H, skin, r, wall, flare = 30.0, 0.8, 1.5, 0.8, 2.0
    for ax, anchored in zip(axes, (False, True)):
        ax.add_patch(Rectangle((-8, 0), 16, H, fc="#f7f7f7", ec="#999999", lw=1))
        for y in range(3, 30, 4):                                       # sparse infill hint
            ax.plot([-8, 8], [y, y + 2], color="#d0d0d0", lw=0.8)
        ax.add_patch(Rectangle((-8, 0), 16, skin, fc=C[0], ec="none"))
        ax.add_patch(Rectangle((-8, H - skin), 16, skin, fc=C[0], ec="none"))
        z0, z1 = ((2.5 + 1.5, H - 4.0) if not anchored else (skin + 0.2, H - skin - 0.2))
        hc = r
        wr = r + wall
        tube = ([(-wr, z0 + hc * 0.3), (-wr, z1 - hc * 0.3), (0, z1 + wall), (wr, z1 - hc * 0.3), (wr, z0 + hc * 0.3), (0, z0 - wall)]
                if not anchored else [(-wr, skin), (-wr, H - skin), (wr, H - skin), (wr, skin)])
        ax.add_patch(Polygon(tube, fc=C[1], ec="none"))
        if anchored:
            fr = wr + flare
            for base, sgn in ((skin, 1), (H - skin, -1)):
                ax.add_patch(Polygon([(-fr, base), (fr, base), (wr, base + sgn * flare), (-wr, base + sgn * flare)],
                                     fc=C[2], ec="none"))
        void = [(-r, z0 + hc), (-r, z1 - hc), (0, z1), (r, z1 - hc), (r, z0 + hc), (0, z0)]
        ax.add_patch(Polygon(void, fc="white", ec="none"))
        ax.set_xlim(-9, 9)
        ax.set_ylim(-1, H + 1)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title("0.4.0: floating in the infill" if not anchored else "0.5.0: skin to skin, flared feet",
                     fontsize=9, color=INK)
        if not anchored:
            ax.annotate("only infill here", xy=(0, 2.3), xytext=(3.2, 6), fontsize=7.5, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
        else:
            ax.annotate("stalagmite foot", xy=(3.2, 1.6), xytext=(3.4, 7), fontsize=7.5, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
            ax.annotate("stalactite foot", xy=(3.2, H - 1.6), xytext=(3.4, H - 7), fontsize=7.5, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
    handles = [Rectangle((0, 0), 1, 1, fc=c) for c in (C[0], C[1], C[2])]
    fig.legend(handles, ["Top / bottom skin", "Tube walls", "Solid feet"], loc="lower center", ncol=3,
               frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(OUT, "fig-anchor-sketch.svg"), format="svg", metadata={"Date": None})
    plt.close(fig)
    print("wrote fig-anchor-sketch.svg")


def fig_wrong_right():
    """The same slices scored by the old plastic count and by the stress calculation."""
    d = load("bench_wrong_right.json")
    pick = [("tri15_w4", "Triangles 15 % + 4 outer walls"), ("triangles", "Triangles 15 %"), ("grid", "Grid 15 %"),
            ("hex8", "Honeycomb 8 mm"), ("rod6", "0.2 mm void, 6 walls"), ("walls4", "4 outer walls"),
            ("column", "20 mm ring column"), ("anch3", "3 mm tubes with feet"), ("gyroid", "Gyroid 15 %"),
            ("cubic20", "Cubic 20 % (reference)"), ("cubic15", "CONTROL: cubic 15 %"), ("tgyroid", "Thick gyroid, 20 mm"),
            ("tiers", "Two slabs"), ("rebar", "Rebar bars")]
    fig, ax = plt.subplots(figsize=(7.4, 5.4), dpi=100)
    for i, (k, lab) in enumerate(reversed(pick)):
        a, b = d[k]["old"], d[k]["new_top"]
        ax.plot([a, b], [i, i], color="#c9c9c9", lw=2.2, zorder=1)
        ax.plot(a, i, "o", ms=9, color="#9a9a9a", zorder=2, label="WRONG: old plastic-counting score" if i == 0 else None)
        ax.plot(b, i, "o", ms=9, color=C[0], zorder=3, label="RIGHT: stress calculation, from the top" if i == 0 else None)
        far = abs(b - a) > 4
        ax.text(max(a, b) + 2.2, i, "%d \u2192 %d" % (round(a), round(b)) if far or round(a) != round(b) else "%d" % round(a),
                va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(len(pick)))
    ax.set_yticklabels([lab for _, lab in reversed(pick)], fontsize=9, color=INK)
    ax.axvline(100, color=INK2, lw=1, ls="--", zorder=0)
    ax.set_xlim(80, 186)
    ax.set_xlabel("Compared with plain cubic infill of the same weight (100 = no better than more infill)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#eeeeee", lw=0.8)
    ax.set_axisbelow(True)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(OUT, "fig-wrong-right.svg"), format="svg", metadata={"Date": None})
    plt.close(fig)
    print("wrote fig-wrong-right.svg")


def fig_fillets():
    """Open box: fillets against simply thicker walls, two loads."""
    d = load("bench_tray.json")
    ctl = d["CONTROL: 1.6 mm, sharp corners"]["g"]
    walls = [n for n in d if "walls and floor" in n or n.startswith("CONTROL")]
    groups = [("Upright corners, 3 and 5 mm", "Upright", C[2], "D"), ("Every inside edge, 3 and 5 mm", "Every", C[0], "o"),
              ("Wall-to-floor edges, 3 and 5 mm", "Wall-to", C[1], "s"), ("3-way corner gussets, 8 and 14 mm", "3-way", C[6], "^")]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.0), dpi=100)
    for ax, c, t in zip(axes, ("fill", "push"), ("Filled: all walls pushed out", "One wall's rim pushed out")):
        ax.plot([100 * d[n]["g"] / ctl for n in walls], [d[n][c]["rel_F98"] for n in walls], "-o", color=INK, lw=2, ms=4,
                label="Just thicker walls and floor")
        ax.plot(100, 100, "o", color=INK, ms=9)
        ax.annotate("CONTROL\n1.6 mm, sharp", (100, 100), xytext=(4, -22), textcoords="offset points", fontsize=8, fontweight="bold")
        for lab, key, col, mk in groups:
            n = [q for q in d if q.startswith(key)]
            ax.plot([100 * d[q]["g"] / ctl for q in n], [d[q][c]["rel_F98"] for q in n], mk, color=col, ms=7, mec="white", label=lab)
        ax.set_xlim(97, 127)
        ax.set_ylim(80, 175)
        ax.set_title(t, fontsize=9.5, loc="left")
        ax.set_xlabel("Weight, % of control")
        tidy(ax)
    axes[0].set_ylabel("Load at first yield, % of control")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    fig.savefig(os.path.join(OUT, "fig-fillets.svg"), format="svg", metadata={"Date": None})
    plt.close(fig)
    print("wrote fig-fillets.svg")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_map()
    fig_bond()
    fig_plate()
    fig_cubes()
    fig_infills()
    fig_rebar()
    fig_stagger()
    fig_anchor()
    fig_anchor_sketch()
    fig_wrong_right()
    fig_fillets()
