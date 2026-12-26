#!/usr/bin/env python3
"""Read the scan's margins on their own: Kant's page references (A 257, B 313).

    python3 scripts/read_margins.py            # every page without a reading yet
    python3 scripts/read_margins.py 430-440    # these PDF pages (again)

Vision reads a whole page well, but it runs a reference into the line beside it, and garbles the braced pairs
("{A 437 / B 465") set beside the two-column pages of the Antinomy. Here the strips left and right of the text
are cut from the page image, enlarged, and read alone. Writes proofreading/readings/vision-margins/NNNN.tsv: each line
read, with its box as fractions of the whole page (x0 y0 x1 y1).

Needs the page images and macOS, as scripts/read_scan.py does.
"""
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_scan import IMAGES, HELPER_SRC, OUT, parse_pages  # noqa: E402
from volumes import LEAF_OF  # noqa: E402

Image.MAX_IMAGE_PIXELS = None


def text_edges(p):
    """The left and right edges of the text, as fractions of the page: from Vision's reading of the whole page,
    the edges most of its long lines share (a line run into a reference sticks out, and is outvoted)."""
    rows = []
    for line in (OUT / "vision-boxes" / f"{p:04d}.tsv").read_text(encoding="utf-8").splitlines():
        if "\t" in line:
            x0, y0, x1, y1 = map(float, line.split("\t")[0].split())
            if x1 - x0 > 0.15:
                rows.append((x0, x1))
    if len(rows) < 5:
        return None
    lefts, rights = sorted(r[0] for r in rows), sorted(r[1] for r in rows)
    return lefts[len(lefts) // 4], rights[len(rights) * 3 // 4]


def bands(strip):
    """The runs of rows of the strip with ink on them: [(top, bottom)] in pixels, specks left out."""
    w, h = strip.size
    data = strip.point(lambda v: 1 if v < 120 else 0).tobytes()
    ink = [sum(data[r * w:(r + 1) * w]) for r in range(h)]
    out, start, gap = [], None, 0
    for r, n in enumerate(ink + [0] * 8):
        if n > 1:
            start = r if start is None else start
            gap = 0
        elif start is not None:
            gap += 1
            if gap > 6:
                end = r - gap + 1
                if end - start > h * 0.006 and sum(ink[start:end]) > 40:
                    out.append((start, end))
                start, gap = None, 0
    return out


def halves(y0, y1, h):
    """A band a pair of references makes (two lines, one brace) is cut in two; a single line is kept whole."""
    pad = int(h * 0.002)
    if y1 - y0 > h * 0.026:
        mid = (y0 + y1) // 2
        return [(y0 - pad, mid + pad), (mid - pad, y1 + pad)]
    return [(y0 - pad, y1 + pad)]


def main():
    pages = parse_pages([a for a in sys.argv[1:] if not a.startswith("--")], {0: len(LEAF_OF[0])})
    redo = "--redo" in sys.argv or len(sys.argv) > 1 and not all(a.startswith("--") for a in sys.argv[1:])
    out_dir = OUT / "vision-margins"
    out_dir.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(IMAGES[0])
    names = sorted(n for n in z.namelist() if n.endswith(".jp2"))
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "vision_ocr"
        subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(exe)], check=True)
        for n, p in enumerate(pages, 1):
            f = out_dir / f"{p:04d}.tsv"
            edges = text_edges(p)
            if edges is None or f.exists() and not redo:
                continue
            jp2, png = Path(tmp) / "page.jp2", Path(tmp) / "page.png"
            jp2.write_bytes(z.read(names[LEAF_OF[0][p]]))
            subprocess.run(["sips", "-s", "format", "png", str(jp2), "--out", str(png)], capture_output=True,
                           check=True)
            page = Image.open(png).convert("L")
            w, h = page.size
            pieces = []                     # (image path, x0, y0, x1, y1 as fractions of the page)
            for a, b in ((0.0, edges[0] - 0.004), (edges[1] + 0.004, 1.0)):
                if b - a < 0.02:
                    continue
                strip = page.crop((int(a * w), 0, int(b * w), h))
                for y0, y1 in bands(strip):
                    for c0, c1 in halves(y0, y1, h):
                        piece = strip.crop((0, c0, strip.size[0], c1))
                        canvas = Image.new("L", (piece.size[0] * 3, piece.size[1] * 3), 255)
                        canvas.paste(piece, (piece.size[0], piece.size[1]))
                        path = Path(tmp) / f"piece{len(pieces)}.png"
                        canvas.save(path)
                        pieces.append((path, a, c0 / h, b, c1 / h))
            rows = []
            if pieces:
                got = subprocess.run([str(exe)] + [str(x[0]) for x in pieces], capture_output=True, text=True,
                                     check=True).stdout
                k = -1
                for line in got.splitlines():
                    if line.startswith("== "):
                        k += 1
                        continue
                    _, x0, y0, x1, y1 = pieces[k]
                    rows.append(f"{x0:.4f} {y0:.4f} {x1:.4f} {y1:.4f}\t{line.split(chr(9), 1)[-1]}")
            f.write_text("\n".join(rows) + "\n", encoding="utf-8")
            if n % 50 == 0 or n == len(pages):
                print(f"{n}/{len(pages)} pages", flush=True)


if __name__ == "__main__":
    main()
