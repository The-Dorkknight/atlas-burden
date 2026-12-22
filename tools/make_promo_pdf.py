# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Two picture-led PDFs to screen-record and narrate over: docs/Atlas-promo-shorts.pdf (9:16) and
docs/Atlas-promo-screen.pdf (16:10). Pictures come from docs/images. Usage: python tools/make_promo_pdf.py"""
import html
import os
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "docs", "images")
PAGES = [  # (caption <= 7 words, ~20 word text, image)
    ("Atlas's Burden", "Who holds up the world inside your 3D print? 43 insides, one box, one control.",
     "atlas-cover.jpg"),
    ("We got strength wrong first", "The old score only counted plastic, so every shape looked the same. Grey was wrong. Blue is the stress calculation.",
     "fig-wrong-right.svg"),
    ("43 insides, one box", "Every inside goes in the same box and is compared with one control: 15 % cubic infill.",
     "league-slices.jpg"),
    ("Triangles beat cubic from the top", "Same weight, same print time, 61 % more load. Add a third outer wall for the other directions.",
     "fig-league-top.svg"),
    ("From the side, the order flips", "Tubes and upright walls lose their lead. Outer walls and flat slabs do the work.",
     "fig-league-side.svg"),
    ("Hidden tubes smuggle in walls", "They help a load along their own length. More walls round a smaller hole help more.",
     "layer-15-walls.jpg"),
    ("Thick strands sit better", "Doubled lines and big thick gyroid cells rest up to 29 % better on the layer below, per gram.",
     "fig-bond.svg"),
    ("Nothing printed yet: help test it", "Free to read and build on, credited. Paper, data and scripts at the link.",
     "atlas-cover.jpg"),
]
CSS = """
@page { margin: 0; }
body { margin: 0; font-family: 'DejaVu Sans', sans-serif; }
.pg { width: %(w)s; height: %(h)s; box-sizing: border-box; page-break-after: always; overflow: hidden;
      background: linear-gradient(160deg, #f3fbef, #ffffff 55%%, #e9f6e6); display: flex; %(dir)s; padding: %(pad)s; }
.pg:last-child { page-break-after: auto; }
.txt { %(txt)s } h1 { color: #1f6b2a; font-size: %(h1)s; margin: 0 0 .3em; } p { font-size: %(p)s; color: #333; margin: 0; }
.pic { %(pic)s; display: flex; align-items: center; justify-content: center; }
.pic img { width: 100%%; height: auto; max-height: 100%%; object-fit: contain; border-radius: 28px; background: #fff; box-shadow: 0 6px 30px rgba(0,0,0,.15); }
.tag { margin-top: .8em; font-size: %(tag)s; color: #2e8b3a; font-weight: bold; }
"""
SHAPES = {
    "shorts": dict(w="1080px", h="1920px", dir="flex-direction: column", pad="160px 120px 400px 70px",
                   txt="flex: 0 0 auto; margin-bottom: 40px;", pic="flex: 1 1 auto; min-height: 0",
                   h1="78px", p="40px", tag="34px"),
    "screen": dict(w="1920px", h="1200px", dir="flex-direction: row", pad="70px",
                   txt="flex: 0 0 560px; margin-right: 50px; display: flex; flex-direction: column; justify-content: center;",
                   pic="flex: 1 1 auto; min-width: 0", h1="72px", p="36px", tag="30px"),
}


def build(shape):
    from playwright.sync_api import sync_playwright
    s = SHAPES[shape]
    parts = []
    for i, (cap, text, img) in enumerate(PAGES):
        tag = "<div class='tag'>WORK IN PROGRESS · v0.1.7-wip</div>" if i == 0 else ""
        if i == len(PAGES) - 1:
            tag = "<div class='tag'>the-dorkknight.github.io/atlas-burden</div>"
        parts.append("<div class='pg'><div class='txt'><h1>%s</h1><p>%s</p>%s</div><div class='pic'><img src='file://%s'></div></div>"
                     % (html.escape(cap), html.escape(text), tag, os.path.join(IMG, img)))
    doc = "<html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>" % (CSS % s, "".join(parts))
    path = os.path.join(tempfile.mkdtemp(), "promo.html")
    open(path, "w").write(doc)
    out = os.path.join(ROOT, "docs", "Atlas-promo-%s.pdf" % shape)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-proxy-server", "--allow-file-access-from-files"])
        pg = b.new_page()
        pg.goto("file://" + path)
        pg.wait_for_load_state("networkidle")
        pg.pdf(path=out, width=s["w"], height=s["h"], print_background=True)
        b.close()
    print("wrote", out, "%.2f MB" % (os.path.getsize(out) / 1e6), flush=True)


if __name__ == "__main__":
    for shape in SHAPES:
        build(shape)
