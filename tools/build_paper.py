# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Build paper.pdf from README.md (md-ready paper).

Paper pages first (A4 portrait), then the "Repo source (Markdown)" pages (A4 landscape, monospace), then every
repo file attached to the PDF with repo-manifest.json, so Repo Pegboard can rebuild the repo from the PDF alone.
Needs: pandoc, Python 3 with playwright (Chromium) and pypdf; qpdf optional.
Usage: python tools/build_paper.py [--out paper.pdf]
"""
import argparse
import datetime
import fnmatch
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLE = "Atlas's Burden"
REPO = "atlas-burden"

CSS = """
@page { size: A4; margin: 16mm 15mm 18mm 15mm; }
body { font-family: 'DejaVu Sans', sans-serif; font-size: 10pt; color: #191919; line-height: 1.45; }
h1 { font-size: 30pt; color: #1f6b2a; margin: 0 0 4pt; }
h1 + p strong { font-size: 13pt; color: #2e8b3a; }
h2 { page-break-before: always; font-size: 17pt; color: #fff; background: linear-gradient(90deg,#2e8b3a,#7cc576);
     padding: 8pt 12pt; border-radius: 10pt; margin-top: 0; }
h3 { font-size: 12.5pt; color: #1f6b2a; border-bottom: 2px solid #cfe8cf; padding-bottom: 2pt; margin-top: 16pt;
     page-break-after: avoid; }
a { color: #1f6b2a; }
body > blockquote:first-of-type { background: #c62828 !important; color: #fff; border-left-color: #7f1010 !important; font-size: 11.5pt; }
h2[id^='appendix-c'], h2[id^='2-wrong'] { background: #c62828; }
h2[id^='appendix-c'] ~ table th { background: #c62828; }
p:has(+ table) { page-break-after: avoid; }
blockquote { background: #fff6dc; border-left: 5pt solid #f2a600; margin: 8pt 0; padding: 6pt 10pt; border-radius: 6pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.6pt; margin: 6pt 0 10pt; page-break-inside: avoid; }
th { background: #2e8b3a; color: #fff; text-align: left; padding: 4pt 5pt; }
td { padding: 3.5pt 5pt; border-bottom: 1px solid #e2ece2; }
tr:nth-child(even) td { background: #f3f9f2; }
img { max-width: 100%; height: auto; }
p[align=center] { text-align: center; page-break-inside: avoid; }
p[align=center] img { max-height: 120mm; }
sub { font-size: 8.4pt; color: #555; }
code { background: #eef5ec; padding: 0 2pt; border-radius: 3pt; font-size: 8.8pt; }
hr { border: 0; border-top: 1px solid #ddd; }
"""

SRC_CSS = """
@page { size: A4 landscape; margin: 10mm 9mm 14mm 9mm; }
body { font-family: 'DejaVu Sans Mono', monospace; font-size: 6.2pt; color: #191919; }
h2 { font-family: 'DejaVu Sans', sans-serif; font-size: 15pt; color: #1f6b2a; margin: 0 0 4pt; }
p.note { font-family: 'DejaVu Sans', sans-serif; font-size: 9pt; }
pre { white-space: pre-wrap; font-family: inherit; font-size: inherit; margin: 0 0 8pt; hyphens: none;
      font-variant-ligatures: none; word-break: normal; overflow-wrap: anywhere; }
"""


def version():
    m = re.search(r"^## (\S+)", open(os.path.join(ROOT, "CHANGELOG.md")).read(), re.M)
    return m.group(1) if m else "0.0.0"


def repo_files():
    ignore = [l.strip() for l in open(os.path.join(ROOT, ".gitignore")) if l.strip() and not l.startswith("#")]
    out = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = sorted(d for d in dns if d not in (".git",) and not any(fnmatch.fnmatch(d + "/", g) for g in ignore))
        for fn in sorted(fns):
            rel = os.path.relpath(os.path.join(dp, fn), ROOT).replace(os.sep, "/")
            if rel == "paper.pdf" or any(fnmatch.fnmatch(fn, g) or fnmatch.fnmatch(rel, g) for g in ignore):
                continue
            out.append(rel)
    return out


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def print_pdf(html_path, pdf_path, footer, landscape=False):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-proxy-server", "--allow-file-access-from-files"])
        page = b.new_page()
        page.goto("file://" + html_path)
        page.wait_for_load_state("networkidle")
        page.pdf(path=pdf_path, format="A4", landscape=landscape, print_background=True,
                 display_header_footer=True, header_template="<span></span>",
                 footer_template='<div style="font-size:7pt;color:#666;width:100%;text-align:center;">' + html.escape(footer)
                 + ' · page <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
                 margin={"top": "14mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
        b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "paper.pdf"))
    a = ap.parse_args()
    ver = version()
    footer = "%s %s · research paper, work in progress · PolyForm Noncommercial 1.0.0" % (TITLE, ver)
    tmp = tempfile.mkdtemp()
    print("1/4 paper pages from README.md", flush=True)
    body = subprocess.run(["pandoc", "-f", "gfm", "-t", "html", os.path.join(ROOT, "README.md")],
                          capture_output=True, text=True, check=True).stdout
    paper_html = os.path.join(tmp, "paper.html")
    open(paper_html, "w").write('<!DOCTYPE html><html><head><meta charset="utf-8"><base href="file://%s/">'
                                "<style>%s</style></head><body>%s</body></html>" % (ROOT, CSS, body))
    print_pdf(paper_html, os.path.join(tmp, "paper.pdf"), footer)

    print("2/4 repo-source pages", flush=True)
    files = repo_files()
    parts = ["<h2>Repo source (Markdown)</h2><p class='note'>This section and the attached files rebuild the GitHub repo. "
             "Repo Pegboard reads the attachments first.</p>"]
    mds = ["README.md"] + [f for f in files if f.endswith(".md") and f != "README.md"]
    for f in mds:
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
        parts.append("<pre>%s</pre>" % html.escape("===== BEGIN FILE: %s | sha256 %s =====\n%s\n===== END FILE: %s =====" %
                                                   (f, sha(os.path.join(ROOT, f)), text, f)))
    rows = ["%s  %d bytes  sha256 %s" % (f, os.path.getsize(os.path.join(ROOT, f)), sha(os.path.join(ROOT, f)))
            for f in files if f not in mds]
    parts.append("<pre>%s</pre>" % html.escape("Other files (content in the PDF attachments only):\n" + "\n".join(rows)))
    src_html = os.path.join(tmp, "source.html")
    open(src_html, "w").write('<!DOCTYPE html><html><head><meta charset="utf-8"><style>%s</style></head><body>%s</body></html>'
                              % (SRC_CSS, "".join(parts)))
    print_pdf(src_html, os.path.join(tmp, "source.pdf"), footer + " · repo source", landscape=True)

    print("3/4 merge and compress", flush=True)
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter()
    for part in ("paper.pdf", "source.pdf"):
        for pg in PdfReader(os.path.join(tmp, part)).pages:
            w.add_page(pg)
    merged = os.path.join(tmp, "merged.pdf")
    with open(merged, "wb") as fh:
        w.write(fh)
    if shutil.which("qpdf"):
        subprocess.run(["qpdf", "--object-streams=generate", "--compress-streams=y", "--recompress-flate",
                        merged, merged + ".q"], check=False)
        if os.path.exists(merged + ".q"):
            os.replace(merged + ".q", merged)

    print("4/4 attach %d repo files + manifest" % len(files), flush=True)
    w = PdfWriter(clone_from=merged)
    manifest = {"format": "md-ready-paper/1", "repo": REPO, "version": ver,
                "built": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "files": []}
    for f in files:
        data = open(os.path.join(ROOT, f), "rb").read()
        w.add_attachment(f, data)
        manifest["files"].append({"path": f, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    w.add_attachment("repo-manifest.json", json.dumps(manifest, indent=1).encode())
    w.add_metadata({"/Title": "%s: experimental infill geometries (%s)" % (TITLE, ver), "/Author": "Matthew Armstrong"})
    with open(a.out, "wb") as fh:
        w.write(fh)
    shutil.rmtree(tmp, ignore_errors=True)
    print("wrote %s  %.2f MB" % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == "__main__":
    sys.exit(main())
