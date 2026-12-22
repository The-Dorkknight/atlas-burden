# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Charts for the league table.  Usage: python league_figs.py league.json outdir [folder with the .npy slices]"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from league_table import table  # noqa: E402

res = json.load(open(sys.argv[1]))
out = sys.argv[2]
T = table(res)
GROUP = {"Upright infill patterns": ("#257de0", "o", "triangles trihex grid tri20"),
         "Upright infill + more outer walls": ("#008a17", "D", "tri15_w3 tri15_w4 tri10_w3 tri10_w4"),
         "More outer walls, cubic inside": ("#6a4ce2", "^", "walls3 walls4 walls3_10 walls4_10"),
         "Tubes and rods": ("#f47230", "s", "anch3 rod2 rod4 rod6 rod4_long float3"),
         "Other shapes": ("#8a8a8a", "v", "gyroid tgyroid sphere rebar tiers column hex8 hex6_5")}
LAB = {"triangles": "Triangles", "grid": "Grid", "tri15_w4": "Triangles + 4 walls", "tri15_w3": "Triangles + 3 walls",
       "tri10_w4": "Triangles 10 % + 4 walls", "walls4": "4 walls", "anch3": "3 mm tubes, feet", "rod4": "0.2 void, 4 walls",
       "rod6": "0.2 void, 6 walls", "float3": "Floating tubes", "rod4_long": "Long taper", "tiers": "Slabs",
       "tgyroid": "Thick gyroid"}
# label placement per chart: name -> (dx, dy, alignment)
R, Lf, B = (7, 4, "left"), (-7, 4, "right"), (7, -12, "left")
PICK = {"z": {"triangles": Lf, "tri15_w4": R, "tri15_w3": R, "walls4": R, "anch3": (7, 5, "left"), "rod6": Lf, "rod4_long": B,
              "float3": B, "tgyroid": (2, -14, "left")},
        "x": {"grid": R, "tri15_w4": (7, -4, "left"), "tri10_w4": Lf, "anch3": R, "rod6": Lf, "rod4_long": B, "tiers": R, "tgyroid": R},
        "shear": {"tri15_w4": (7, 1, "left"), "walls4": Lf, "anch3": B, "rod6": Lf, "tgyroid": R}}
plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "svg.hashsalt": "atlas", "font.family": "DejaVu Sans"})
for name, c, t in zip(("top", "side", "rack"), ("z", "x", "shear"), ("Squashed from the top", "Squashed from the side", "Racked (top pushed sideways)")):
    fig, ax = plt.subplots(figsize=(7.4, 4.3), dpi=100)
    cu = [T["cubic%d" % d] for d in (10, 15, 20, 25, 30, 40)]
    ax.plot([q["weight"] for q in cu], [q["strong_" + c] for q in cu], "-", color="#191919", lw=2, label="Plain cubic infill, 10 to 40 %")
    for d, q in zip((10, 15, 20, 25, 30, 40), cu):
        big = d in (15, 20)
        ax.plot(q["weight"], q["strong_" + c], "o", color="#191919", ms=9 if big else 4, zorder=5)
        if big:
            ax.annotate("CONTROL 15 %" if d == 15 else "20 %", (q["weight"], q["strong_" + c]), xytext=(7, -13),
                        textcoords="offset points", fontsize=8.5, fontweight="bold")
    for g, (col, mk, names) in GROUP.items():
        n = names.split()
        ax.plot([T[k]["weight"] for k in n], [T[k]["strong_" + c] for k in n], mk, color=col, ms=6.5, mec="white", mew=0.8, label=g, zorder=6)
        for k in n:
            if k in PICK[c]:
                dx, dy, ha = PICK[c][k]
                ax.annotate(LAB[k], (T[k]["weight"], T[k]["strong_" + c]), xytext=(dx, dy), ha=ha,
                            textcoords="offset points", fontsize=7.8, color="#444444")
    ax.set_title(t + ": load at first yield against weight (control = 100)", fontsize=10, loc="left")
    ax.set_xlabel("Weight, % of control")
    ax.set_ylabel("Load, % of control")
    ax.set_xlim(78, 192)
    ax.grid(color="#eeeeee")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=7.8, loc="lower right" if c == "z" else "upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig-league-%s.svg" % name), metadata={"Date": None})
    plt.close(fig)
if len(sys.argv) > 3:
    from PIL import Image, ImageDraw, ImageFont
    N = [("cubic15", "Control: cubic 15 %"), ("triangles", "Triangles 15 %"), ("tri15_w4", "Triangles + 4 walls"), ("anch3", "3 mm tubes, feet"),
         ("rod4", "0.2 void, 4 walls"), ("rod4_long", "Long 8 mm taper"), ("hex8", "Honeycomb"), ("tgyroid", "Thick gyroid")]
    f = ImageFont.truetype(matplotlib.get_data_path() + "/fonts/ttf/DejaVuSans.ttf", 17)
    W = Image.new("RGB", (4 * 262 - 10, 2 * 470 - 16), "white")
    d = ImageDraw.Draw(W)
    for q, (n, t) in enumerate(N):
        r = np.load(os.path.join(sys.argv[3], n + ".npy"))
        x, y = (q % 4) * 262, (q // 4) * 470
        d.text((x, y), t, fill="#191919", font=f)
        for im, dy, hh in ((r[75], 26, 252), (r[::-1, 100, :], 284, 170)):
            a = np.clip(im, 0, 1)[..., None]
            rgb = (255 * (1 - a) + np.array([37, 125, 224]) * a).astype("uint8")
            W.paste(Image.fromarray(rgb).resize((252, hh if hh == 252 else 189), Image.LANCZOS).crop((0, 0, 252, hh)), (x, y + dy))
    W.save(os.path.join(out, "league-slices.jpg"), quality=80, optimize=True)
