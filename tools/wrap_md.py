# Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
# Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
# Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
"""Hard-wrap Markdown prose at 100 characters (tables, headings, code untouched) so the PDF's repo-source pages
can show every line without wrapping. Markdown renders the same. Usage: python tools/wrap_md.py FILE..."""
import re
import sys
import textwrap

W = 100


def wrap(text):
    out, code = [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
        if code or len(line) <= W or line.startswith(("|", "#", "```", "    ", "\t")):
            out.append(line)
            continue
        kw = dict(break_long_words=False, break_on_hyphens=False)
        m = re.match(r"^(\s*(?:[-*+]|\d+\.)\s+)(.*)$", line)
        if m:
            out += textwrap.wrap(m.group(2), W, initial_indent=m.group(1), subsequent_indent=" " * len(m.group(1)), **kw)
        elif line.startswith("> "):
            out += textwrap.wrap(line[2:], W, initial_indent="> ", subsequent_indent="> ", **kw)
        else:
            ind = re.match(r"^\s*", line).group(0)
            out += textwrap.wrap(line.strip(), W, initial_indent=ind, subsequent_indent=ind, **kw)
    return "\n".join(out)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        open(f, "w", encoding="utf-8").write(wrap(t))
