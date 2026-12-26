#!/usr/bin/env python3
"""Vision's reading of the two-column pages, column by column.

    python3 scripts/read_words.py            # the pages of reconcile.COLUMNS, and the other copy's leaves of them

The Antinomy (pp. 397-421) is set in two columns, Thesis and Antithesis. Read whole, such a page comes out of Vision
with a line of each column run together now and then. The hOCR of each copy keeps its columns apart: from it the page
is cut into its blocks (the full-width lines, and each column of each two-column block), each block is read by
itself, and the readings are put in reading order, with "{left}" and "{right}" before each column (as
scripts/columns.py orders the hOCR). Writes proofreading/readings/vision-columns/NNNN.txt (the scan) and
vision-columns-NAME/LLLL.txt (the other copy), a line of text a line.
"""
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_scan import IMAGES, OUT, HELPER_SRC  # noqa: E402
import columns  # noqa: E402
import reconcile  # noqa: E402
from volumes import LEAF_OF  # noqa: E402

Image.MAX_IMAGE_PIXELS = None


def hocr_lines(path, leaf):
    """One leaf of an hOCR: [(words, size)] with pixel boxes, the page's width and height."""
    import html
    import re
    page = path.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:][leaf]
    W, H = map(int, re.search(r"bbox \d+ \d+ (\d+) (\d+)", page).groups())
    lines = []
    for m in re.finditer(r'(?s)class="ocr_line"[^>]*title="([^"]*)"(.*?)(?=class="ocr_line"|$)', page):
        words = [(tuple(int(x) for x in b.split()), html.unescape(w)) for b, w in
                 re.findall(r'class="ocrx_word"[^>]*title="bbox (\d+ \d+ \d+ \d+)[^"]*"[^>]*>([^<]*)<', m.group(2))]
        words = [(b, w) for b, w in words if w.strip()]
        if words:
            lines.append((words, 0.0))
    return lines, W, H


def regions(lines, W):
    """The page's blocks from its hOCR, [(side, (x0, y0, x1, y1))] in reading order; None if not in two columns."""
    g = columns.gutter(lines, W, known=True)
    if g is None:
        return None
    col = reconcile.column([(ws[0][0][0], ws[-1][0][2]) for ws, _ in lines], W)
    kept = [([w for w in ws if reconcile.in_part(w[0][0], w[0][2], col, W, "body")], s) for ws, s in lines]
    order = columns.columnize(kept, W, g)
    out, cur = [], None
    for text, box, _, side in order:
        if columns.is_marker(text) or side == "F" and (cur is None or cur[0] != "F"):
            cur = [side, list(box), False]
            out.append(cur)
            if columns.is_marker(text):
                continue
        r = cur[1]
        r[0], r[1], r[2], r[3] = min(r[0], box[0]), min(r[1], box[1]), max(r[2], box[2]), max(r[3], box[3])
    left, right = col
    result = []
    for side, (x0, y0, x1, y1), _ in out:
        if side == "L":
            x0, x1 = left - 0.01 * W, g
        elif side == "R":
            x0, x1 = g, right + 0.01 * W
        else:
            x0, x1 = left - 0.01 * W, right + 0.01 * W
        result.append((side, (x0, y0 - 0.004 * W, x1, y1 + 0.004 * W)))
    return result


def read(exe, tmp, data, lines, W, H, out):
    blocks = regions(lines, W)
    if blocks is None:
        return False
    jp2, png = Path(tmp) / "page.jp2", Path(tmp) / "page.png"
    jp2.write_bytes(data)
    subprocess.run(["sips", "-s", "format", "png", str(jp2), "--out", str(png)], capture_output=True, check=True)
    page = Image.open(png).convert("L")
    sx, sy = page.size[0] / W, page.size[1] / H         # the hOCR's pixels to the image's
    paths = []
    for k, (side, (x0, y0, x1, y1)) in enumerate(blocks):
        crop = page.crop((int(max(0, x0) * sx), int(max(0, y0) * sy), int(x1 * sx), int(y1 * sy)))
        canvas = Image.new("L", (crop.size[0] + 200, crop.size[1] + 200), 255)
        canvas.paste(crop, (100, 100))
        p = Path(tmp) / f"block{k}.png"
        canvas.save(p)
        paths.append(p)
    got = subprocess.run([str(exe)] + [str(p) for p in paths], capture_output=True, text=True, check=True).stdout
    texts, k = [], -1
    for line in got.splitlines():
        if line.startswith("== "):
            k += 1
            side = blocks[k][0]
            if side != "F":
                texts.append("{left}" if side == "L" else "{right}")
            continue
        texts.append(line.split("\t", 1)[-1])
    out.write_text("\n".join(texts) + "\n", encoding="utf-8")
    return True


def main():
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "vision_ocr"
        subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(exe)], check=True)
        z = zipfile.ZipFile(IMAGES[0])
        names = sorted(n for n in z.namelist() if n.endswith(".jp2"))
        out = OUT / "vision-columns"
        out.mkdir(exist_ok=True)
        hocr = reconcile.HOCR[0]
        for p in sorted(reconcile.COLUMNS):
            leaf = LEAF_OF[0][p]
            lines, W, H = hocr_lines(hocr, leaf)
            read(exe, tmp, z.read(names[leaf]), lines, W, H, out / f"{p:04d}.txt")
        for name, ranges in reconcile.COLUMN_LEAVES.items():
            wz = zipfile.ZipFile(reconcile.WIT / f"{name}_jp2.zip")
            wnames = sorted(n for n in wz.namelist() if n.endswith(".jp2"))
            out = OUT / f"vision-columns-{name}"
            out.mkdir(exist_ok=True)
            for leaf in (n for lo, hi in ranges for n in range(lo, hi + 1)):
                lines, W, H = hocr_lines(reconcile.WIT / f"{name} hOCR.html", leaf)
                read(exe, tmp, wz.read(wnames[leaf]), lines, W, H, out / f"{leaf:04d}.txt")
        print("done")


if __name__ == "__main__":
    main()
