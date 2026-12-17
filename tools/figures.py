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
                     "ytick.color": INK2, "svg.fonttype": "none", "font.family": "DejaVu Sans"})


def load(name):
    return json.load(open(os.path.join(DATA, name)))


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#eeeeee", lw=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), format="svg")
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
            ("Sphere +\ntower", d["sphere_void_tower"])]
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


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_map()
    fig_bond()
    fig_plate()
    fig_cubes()
    fig_infills()
    fig_rebar()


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


if __name__ == "__main__":
    fig_stagger()
