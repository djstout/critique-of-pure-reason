"""The two-column pages of the Antinomy, in reading order.

The Antinomy's four conflicts (pp. 397-421) are set side by side, the Thesis and its proof, then the Observation on it,
in the left column, the Antithesis and the Observation on it in the right; headings and the notes run the full width
between. Each reading of such a page is turned into lines in reading order: down the page, block by block, each
block's left column and then its right, the two begun by a line "{left}" and "{right}" (scripts/layout.py joins each
column to the same column on the pages before and after).

lines are [(words, size)], each word ((x0, y0, x1, y1), text) in any unit, the page's width W in that unit.
"""
import re


def gutter(lines, W, known=False):
    """The x of the gap between the columns, or None when the page is not set in two. known: the page is one of the
    two-column pages, though one column may be empty (the conflict's Thesis ended on the page before): the x in the
    middle of the page that the fewest lines cross."""
    boxes = [[b for b, _ in ws] for ws, _ in lines if ws]
    if known:
        def cover(x):
            return sum(1 for bs in boxes if any(b[0] - 0.004 * W <= x <= b[2] + 0.004 * W for b in bs))
        return min((cover(W * k / 100), abs(k - 50), W * k / 100) for k in range(35, 66))[2]
    if len(boxes) < 10:
        return None
    left = sorted(bs[0][0] for bs in boxes)[len(boxes) // 10]
    right = sorted(bs[-1][2] for bs in boxes)[len(boxes) * 9 // 10]
    best = None
    for k in range(35, 66):
        x = left + (right - left) * k / 100
        cover = sum(1 for bs in boxes if any(b[0] - 0.004 * W <= x <= b[2] + 0.004 * W for b in bs))
        if best is None or cover < best[0]:
            best = (cover, x)
    cover, x = best
    sides = sum(1 for bs in boxes if bs[-1][2] < x and bs[-1][2] - bs[0][0] > 0.2 * (right - left)
                or bs[0][0] > x and bs[-1][2] - bs[0][0] > 0.2 * (right - left)
                or any(a[2] < x < b[0] for a, b in zip(bs, bs[1:])))
    return x if sides >= 10 and cover < 0.6 * len(boxes) else None


def box_of(ws):
    return (min(b[0] for b, _ in ws), min(b[1] for b, _ in ws), max(b[2] for b, _ in ws), max(b[3] for b, _ in ws))


def columnize(lines, W, g=None, known=False):
    """-> [(text, box, size, side)] in reading order, side "F" (full width), "L" or "R"; with a marker line before
    each column's part of a block. The page as it was when it is not set in two columns."""
    g = g if g is not None else gutter(lines, W, known)
    if g is None:
        return [(" ".join(t for _, t in ws), box_of(ws), size, "F") for ws, size in lines if ws]
    parts = []                                  # (top, side, words, size)
    # the width of a letter, to tell a word's box that takes in the gutter (one copy's hOCR runs each word's box on
    # to the next word's)
    per = sorted((b[2] - b[0]) / len(w.strip()) for ws, _ in lines for b, w in ws if len(w.strip()) >= 3)
    letter = per[len(per) // 2] if per else 0
    head = min((box_of(ws)[1] for ws, _ in lines if ws), default=None)
    for ws, size in lines:
        if not ws:
            continue
        if box_of(ws)[1] == head:                    # the running head
            parts.append((head, "F", ws, size))
            continue
        if len(ws) == 1 and re.fullmatch(r"\W*[\dIlOo]{1,3}\W*", ws[0][1]) and ws[0][0][1] < 0.08 * W * 1.6:
            parts.append((ws[0][0][1], "F", ws, size))       # the page number of the head
            continue
        crossing = any(b[0] < g < b[2] for b, _ in ws)
        if crossing and len(ws) > 1:
            # a line of each column read as one, a word's box run over the gutter: cut at the widest gap near it
            gaps = [(ws[i + 1][0][0] - ws[i][0][2], i) for i in range(len(ws) - 1)
                    if abs((ws[i + 1][0][0] + ws[i][0][2]) / 2 - g) < 0.08 * W]
            if gaps and max(gaps)[0] > 0.012 * W:
                i = max(gaps)[1]
                parts.append((box_of(ws[:i + 1])[1], "L", ws[:i + 1], size))
                parts.append((box_of(ws[i + 1:])[1], "R", ws[i + 1:], size))
                continue
            over = [i for i, (b, w) in enumerate(ws) if b[0] < g < b[2] and i + 1 < len(ws)
                    and b[2] - b[0] > len(w.strip()) * letter + 0.015 * W]
            if over and letter:
                i = over[0]
                parts.append((box_of(ws[:i + 1])[1], "L", ws[:i + 1], size))
                parts.append((box_of(ws[i + 1:])[1], "R", ws[i + 1:], size))
                continue
        if crossing:
            parts.append((box_of(ws)[1], "F", ws, size))
            continue
        lw = [w for w in ws if w[0][2] <= g]
        rw = [w for w in ws if w[0][0] >= g]
        for side, part in (("L", lw), ("R", rw)):
            if part:
                parts.append((box_of(part)[1], side, part, size))
    parts.sort(key=lambda p: p[0])
    # a note's short last line, after its full-width lines and before the next note or the foot: full width too
    for i, (top, side, ws, size) in enumerate(parts):
        if side == "L" and i and parts[i - 1][1] == "F" and (i + 1 == len(parts) or parts[i + 1][1] == "F"):
            parts[i] = (top, "F", ws, size)
    out, block = [], []

    def flush():
        for side, name in (("L", "{left}"), ("R", "{right}")):
            mine = [p for p in block if p[1] == side]
            if mine:
                b = box_of(mine[0][2])
                out.append((name, (b[0], b[1], b[0], b[1]), mine[0][3], side))
                out.extend((" ".join(t for _, t in ws), box_of(ws), size, side) for _, _, ws, size in mine)
        block.clear()

    for p in parts:
        if p[1] == "F":
            flush()
            out.append((" ".join(t for _, t in p[2]), box_of(p[2]), p[3], "F"))
        else:
            block.append(p)
    flush()
    return out


def vision_words(path):
    """A word file of scripts/read_words.py -> lines [(words, 0)], boxes as fractions of the page, by Vision's line."""
    lines = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        if not row.strip():
            continue
        li, box, word = row.split("\t")
        lines.setdefault(int(li), []).append((tuple(map(float, box.split())), word))
    return [(sorted(ws), 0) for _, ws in sorted(lines.items())]


def is_marker(text):
    return re.fullmatch(r"\{(left|right)\}", text.strip()) is not None
