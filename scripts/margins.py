#!/usr/bin/env python3
"""Kant's pages, printed in the margin: A for the first edition (1781), B for the second (1787).

    python3 scripts/margins.py          # checks them and writes proofreading/margins.md

Each reference stands beside the line in which that page of Kant's edition begins ("A 257", "B 313"; in the prefaces
"A vii", "B xv"). Two readings give them: the Archive's OCR of the scan, which keeps words outside the column apart
(reconcile.base_pages(part="margin")), and Vision's, which runs a reference into the line beside it
(reconcile.margin_refs). They are paired by height on the page. A reference is taken when both readings agree, or
when one alone has it and it is the next number of its series; every other is listed in proofreading/margins.md and
decided in MARGIN_FIXES, from the scan.

Each series must rise without a step back through the book: B runs from the dedication (B iii) to the end; A has gaps
where the second edition rewrote a passage (the B text is printed, the A text after it or in an appendix), so it is
only required to rise within each stretch the book prints.

notes() gives layout.py {PDF page: [(top of the reference, "A 257")]}, the top in the hOCR's pixels.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "proofreading" / "margins.md"
ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi",
         "xvii", "xviii", "xix", "xx", "xxi", "xxii", "xxiii", "xxiv", "xxv", "xxvi", "xxvii", "xxviii", "xxix", "xxx",
         "xxxi", "xxxii", "xxxiii", "xxxiv", "xxxv", "xxxvi", "xxxvii", "xxxviii", "xxxix", "xl", "xli", "xlii", "xliii",
         "xliv"]
DIGIT = str.maketrans("IlOoSgzi", "11005921")

# Decided on the scan: (PDF page, the reading or readings found, comma-separated) -> the reference(s) printed, "" for
# none (a speck, a note figure)
MARGIN_FIXES = {}

# References no reading has, read off the scan: proofreading/margin-additions.txt, a line to each, "PDF height ref
# [side]": the height a fraction of the page's, the side (L or R) the column a two-column page prints it beside.
ADDED = {}
for line in (ROOT / "proofreading" / "margin-additions.txt").read_text().splitlines():
    if line.strip():
        f = line.split()
        ADDED.setdefault(int(f[0]), []).append((float(f[1]), f"{f[2]} {f[3]}", f[4] if len(f) > 4 else ""))


def norm(r):
    """A reading of a reference -> ("A", 257) or ("B", "xv"), or None."""
    r = r.translate(reconcile.LOOKALIKE_REF).strip("{(\\|[ ")
    m = re.fullmatch(r"\s*([AB])\s*\.?\s*([0-9IlOoSgzi]{1,3}|[xvil]{1,7})\s*\.?\s*", r)
    if not m:
        return None
    s, n = m.groups()
    if re.fullmatch(r"[xvil]+", n) and (len(n) > 1 or n in "xv"):
        for k in (n, n.replace("l", "i")):
            if k in ROMAN:
                return s, k
        return None
    d = n.translate(DIGIT)
    return (s, int(d)) if d.isdigit() else None


def label(r):
    return f"{r[0]} {r[1]}"


EDGE_REF = rf"(?<![\w,;:-])({reconcile.MARGIN_REF})"


def edge_refs(text):
    """The references a line of a reading starts or ends with, or is made of."""
    t = text.translate(reconcile.LOOKALIKE_REF).strip()
    if re.fullmatch(rf"{EDGE_REF}(?:\s*{EDGE_REF})?", t):
        return re.findall(EDGE_REF, t)
    out = []
    m = re.match(rf"{EDGE_REF}\s+(?=\S)", t)
    if m and not re.match(r"[AB] \d+\s*[-–,]", t):
        out.append(m.group(1))
    m = re.search(rf"\s{EDGE_REF}$", t)
    if m and not re.search(r"(?:in|of|cf\.|see|and|to|p\.|pp\.)\s+[^\s]+$", t, re.I):
        out.append(m.group(1))
    return out


def ia_refs(p):
    """The Archive's reading: [(top, text)] of each reference, in the margins or at a line's edge."""
    out = []
    for part in ("margin", "body"):
        for text, bbox, _ in reconcile.base_pages(part=part).get(p, []):
            out += [(bbox[1], r) for r in edge_refs(text)]
    return out


def vision_refs(p, height):
    return [(b[1] * height, r) for b, t in reconcile.vision_rows(p) for r in edge_refs(t)]


MARGINS = ROOT / "proofreading" / "readings" / "vision-margins"


def bare(raw):
    """A reading of the margin reading's piece -> ("A", 257), ("B", "xv"), (None, 257) when the letter is lost
    (the scan cuts it off at the page's edge), or None."""
    t = raw.translate(reconcile.LOOKALIKE_REF)
    t = re.sub(r"[•·:;$}{)(|\\\[\]'\"‘’“”*^~_]", " ", t).strip(" .,J")
    t = re.sub(r"^[38]\s+(?=[0-9xvi])", "B ", t)       # B read as 3 or 8
    t = re.sub(r"^4\s+(?=[0-9xvi])", "A ", t)           # A read as 4
    r = norm(t)
    if r:
        return r
    m = re.fullmatch(r"([0-9IlOoSgzi]{1,3})", t)
    if m and re.search(r"\d", t):
        d = t.translate(DIGIT)
        return (None, int(d)) if d.isdigit() else None
    return None


def margin_reading(p, height):
    """The margin reading: [(top, ref, raw)], ref ("A", 257) or (None, 257); in a braced pair (two pieces cut
    from one band, the upper's foot below the lower's head) the upper is A and the lower B."""
    f = MARGINS / f"{p:04d}.tsv"
    if not f.exists():
        return []
    rows = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if "\t" in line:
            box, text = line.split("\t", 1)
            rows.append((tuple(map(float, box.split())), text))
    out = []
    for k, (b, text) in enumerate(rows):
        r = bare(text)
        if not r:
            out.append((b[1] * height, None, text))
            continue
        pair_below = k + 1 < len(rows) and rows[k + 1][0][0] == b[0] and rows[k + 1][0][1] < b[3]
        pair_above = k and rows[k - 1][0][0] == b[0] and rows[k - 1][0][3] > b[1]
        if r[0] is None and (pair_below or pair_above):
            r = ("A" if pair_below else "B", r[1])
        out.append((b[1] * height, r, text))
    return out


def page_refs(p, height):
    """[(top, ref, raw, readings)] for one page: each reference any reading has, with the readings that have it;
    ref (None, 257) when no reading gives its letter."""
    found = {}
    sources = [("Archive", [(t, norm(raw), raw) for t, raw in ia_refs(p)]),
               ("Vision", [(t, norm(raw), raw) for t, raw in vision_refs(p, height)]),
               ("Margin", margin_reading(p, height))]
    for who, refs in sources:
        for top, r, raw in refs:
            key = r or ("?", raw)
            if key in found:
                found[key][2].add(who)
            else:
                found[key] = [top, raw, {who}]
    # a number without its letter, that another reading gives with one: the same reference
    for key in [k for k in found if k[0] is None]:
        for s in "AB":
            if (s, key[1]) in found:
                found[s, key[1]][2] |= found.pop(key)[2]
                break
    return sorted(((top, None if k[0] == "?" else k, raw, who) for k, (top, raw, who) in found.items()),
                  key=lambda x: x[0])


def candidates():
    """Every reference any reading has, in the book's order: [(page, top, series, value, weight, raw)]; a number
    without its letter is a candidate in both series, at half weight."""
    sizes = __import__("layout").page_sizes()
    out = []
    for p in reconcile.PAGES:
        if p in reconcile.NO_MARGIN or p not in sizes:
            continue
        found, start = page_refs(p, sizes[p][1]), len(out)
        for y, ref, side in ADDED.get(p, []):
            r = norm(ref)
            out.append((p, y * sizes[p][1], r[0], value(r), 10, f"added {side}".strip()))
            found = [f for f in found if f[1] != r]
        for top, r, raw, who in found:
            fixed = MARGIN_FIXES.get((p, raw))
            if fixed is not None:
                if fixed:
                    r = norm(fixed)
                    out.append((p, top, r[0], value(r), 10, raw))
                continue
            if r and r[0] is None:
                out += [(p, top, s, value((s, r[1])), len(who) / 2, raw) for s in "AB"]
            elif r:
                out.append((p, top, r[0], value(r), len(who), raw))
            elif len(raw.replace(" ", "")) > 3:
                out.append((p, top, "?", 0, 0, raw))
        # in the page's order: by height, a two-column page's right column after its left
        out[start:] = sorted(out[start:], key=lambda c: (c[5] == "added R", c[1]))
    return out


def best_run(items):
    """The heaviest run of strictly rising values (each item (value, weight)): the indices taken."""
    n = len(items)
    score, prev = [0.0] * n, [-1] * n
    for i, (v, w) in enumerate(items):
        score[i] = w
        for j in range(max(0, i - 60), i):           # a run's step is short: look back a little way
            if items[j][0] < v and (v - items[j][0] <= 30 or items[j][0] < 1000 <= v) and score[j] + w > score[i]:
                score[i], prev[i] = score[j] + w, j
    if not n:
        return set()
    i = max(range(n), key=lambda k: score[k])
    taken = set()
    while i >= 0:
        taken.add(i)
        i = prev[i]
    return taken


def segments(items):
    """The A series goes back where the book prints a first-edition passage after the second edition's (its pages
    earlier than those just printed): split it where two readings agree on a value well below the last agreed."""
    cut, last = [0], None
    for k, (v, w) in enumerate(items):
        if w >= 2:
            if last is not None and v < last - 5:
                cut.append(k)
            last = v
    cut.append(len(items))
    return [range(a, b) for a, b in zip(cut, cut[1:])]


def notes(report=False):
    cands = candidates()
    taken, problems, gaps = set(), [], []
    for series in "AB":
        idx = [k for k, c in enumerate(cands) if c[2] == series]
        items = [(cands[k][3], cands[k][4]) for k in idx]
        for seg in segments(items):
            sub = [items[k] for k in seg]
            run = sorted(seg[i] for i in best_run(sub))
            taken.update(idx[k] for k in run)
            vals = [(cands[idx[k]][3], cands[idx[k]][0]) for k in run]
            for (v1, p1), (v2, p2) in zip(vals, vals[1:]):
                if v2 != v1 + 1:
                    gaps.append(f"| {series} | {show(v1)} (PDF {p1}) | {show(v2)} (PDF {p2}) |")
    # two readings agreeing is enough, though out of series (the A series steps back by a page or two where the book
    # prints a first-edition passage)
    have = {(cands[k][0], cands[k][2], cands[k][3]) for k in taken}
    for k, (p, top, series, v, w, raw) in enumerate(cands):
        # (but not a roman page past the prefaces: "All" at a line's start read as "A ll")
        if k not in taken and series in "AB" and w >= 2 and (p, series, v) not in have and not (v < 1000 and p > 60):
            if series == "B" and (p - 1, "B", v) in have:
                continue
            taken.add(k)
            have.add((p, series, v))
    gaps = []
    for series in "AB":
        vals = [(cands[k][3], cands[k][0]) for k in sorted(taken) if cands[k][2] == series]
        seen = {v for v, _ in vals}
        for (v1, p1), (v2, p2) in zip(vals, vals[1:]):
            if v2 > v1 + 1 and v2 - v1 < 30 and not all(v in seen for v in range(v1 + 1, v2)):
                gaps.append(f"| {series} | {show(v1)} (PDF {p1}) | {show(v2)} (PDF {p2}) |")
    result = {}
    for k, (p, top, series, v, w, raw) in enumerate(cands):
        if k in taken and not (v < 1000 and p > 60):      # (no roman page past the prefaces: "All" read as "A ll")
            result.setdefault(p, []).append((top, f"{series} {show(v)}"))
        elif w == int(w) and (w >= 2 or series == "?" or w == 1):
            if not (w == 1 and series != "?" and any(c[0] == p and c[2] == series and c[3] == v and j in taken
                                                    for j, c in enumerate(cands))):
                problems.append(f"| {p} | {reconcile.printed_page(p)} | {raw} | {'both' if w >= 2 else 'one'} |")
    if report:
        OUT.write_text("# Marginal references to settle\n\nBy scripts/margins.py: each reading left out of its "
                       "series; decide it on the scan in margins.MARGIN_FIXES.\n\n| PDF | p. | reading | readings |\n"
                       "|---|---|---|---|\n" + "\n".join(problems) + "\n\n## Where a series does not go on by one\n\n"
                       "| series | from | to |\n|---|---|---|\n" + "\n".join(gaps) + "\n", encoding="utf-8")
        n = sum(len(v) for v in result.values())
        print(f"{n} references on {len(result)} pages; {len(problems)} left out; {len(gaps)} breaks in the series")
    return {p: sorted(v) for p, v in result.items()}


def show(v):
    return ROMAN[v] if v < 1000 else str(v - 1000)


def value(r):
    return ROMAN.index(r[1]) if isinstance(r[1], str) else 1000 + r[1]


def follows(last, r):
    """The reference comes after the last of its series (B strictly by one; A within a stretch, by up to a few)."""
    prev = last[r[0]]
    if prev is None:
        return True
    d = value(r) - value(prev)
    if isinstance(r[1], int) and isinstance(prev[1], str):
        return r[1] <= 3
    return 1 <= d <= (2 if r[0] == "B" else 4)


if __name__ == "__main__":
    notes(report=True)
