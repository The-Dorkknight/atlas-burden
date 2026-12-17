# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Check paper.pdf rebuilds the repo: attachments match the files and manifest, and every Markdown file in the
visible "Repo source" pages comes back byte for byte. The visible text is rebuilt from word positions
(pdftotext -bbox): the monospace grid gives back every space and every blank line, including blank lines that
fall at a page break. Also checks that every relative link and image in the Markdown resolves.
Usage: python tools/check_paper.py"""
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def visible_text(pdf):
    """Monospace lines of the repo-source pages, rebuilt on their character grid."""
    import html as h
    xml = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True, check=True).stdout
    pages, started = [], False
    for ph, pg in re.findall(r'<page width="[\d.]+" height="([\d.]+)">(.*?)</page>', xml, re.S):
        words = [(float(a), float(b), float(c), float(d), h.unescape(t)) for a, b, c, d, t in
                 re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pg)]
        if not started:
            started = any(w[4] == "(Markdown)" for w in words)     # the repo-source pages start here
            if not started:
                continue
        mono = [w for w in words if 6.5 < w[3] - w[1] < 8.0          # the 6.2 pt monospace text only,
                and w[3] < float(ph) - 40]                            # not the page footer
        if not mono:
            continue
        rows = {}
        for w in mono:
            rows.setdefault(round(w[1], 1), []).append(w)
        pages.append(sorted(rows.items()))
    if not pages:
        return ""
    allw = [w for p in pages for _y, ws in p for w in ws if len(w[4]) >= 8]
    cw = sum((w[2] - w[0]) / len(w[4]) for w in allw) / len(allw)
    x0 = min(w[0] for p in pages for _y, ws in p for w in ws)
    ys = [y for p in pages for y, _ws in p]
    steps = sorted(b - a for p in pages for (a, _), (b, _) in zip(p, p[1:]))
    lh = steps[len(steps) // 4]                                        # the plain line pitch
    top = min(p[0][0] for p in pages[1:]) if len(pages) > 1 else pages[0][0][0]
    bottom = max(p[-1][0] for p in pages)
    out = []
    for i, p in enumerate(pages):
        if i:
            out += [""] * max(0, round((p[0][0] - top) / lh))          # blank lines at the top of a page
        prev = None
        for y, ws in p:
            if prev is not None:
                out += [""] * max(0, round((y - prev) / lh) - 1)
            ws = sorted(ws)
            line, col = "", 0
            for w in ws:
                start = round((w[0] - x0) / cw)
                line += " " * max(0 if not line else 1, start - col) + w[4]
                col = start + len(w[4])
            out.append(line)
            prev = y
        if i < len(pages) - 1:
            out += [""] * max(0, round((bottom - prev) / lh))          # blank lines at the bottom of a page
    return "\n".join(out)


def main():
    from pypdf import PdfReader
    pdf = os.path.join(ROOT, "paper.pdf")
    att = PdfReader(pdf).attachments
    man = json.loads(att["repo-manifest.json"][0])
    problems = []
    for f in man["files"]:
        data = att[f["path"]][0]
        if hashlib.sha256(data).hexdigest() != f["sha256"]:
            problems.append("attachment differs from manifest: " + f["path"])
        p = os.path.join(ROOT, f["path"])
        if not os.path.exists(p) or open(p, "rb").read() != data:
            problems.append("attachment differs from repo file: " + f["path"])
    text = visible_text(pdf)
    found = 0
    for m in re.finditer(r"===== BEGIN FILE: (\S+) \| sha256 (\w+) =====\n(.*?)\n===== END FILE: \1 =====", text, re.S):
        found += 1
        if m.group(2) not in (hashlib.sha256(m.group(3).encode()).hexdigest(),
                              hashlib.sha256((m.group(3) + "\n").encode()).hexdigest()):
            problems.append("visible text does not rebuild " + m.group(1))
    for dp, _d, fns in os.walk(ROOT):
        if ".git" in dp:
            continue
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            md = os.path.join(dp, fn)
            for link in re.findall(r"\]\(([^)#\s]+)", open(md).read()) + re.findall(r'src="([^"]+)"', open(md).read()):
                if "://" in link or link.startswith("mailto:"):
                    continue
                if not os.path.exists(os.path.join(os.path.dirname(md), link)):
                    problems.append("broken link in %s: %s" % (os.path.relpath(md, ROOT), link))
    print("attachments: %d files checked; visible Markdown files: %d" % (len(man["files"]), found))
    for p in problems:
        print("PROBLEM:", p)
    print("RESULT:", "PASS" if not problems else "FAIL")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
