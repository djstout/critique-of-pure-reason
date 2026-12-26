"""The book's scan, and where each PDF page is among the scan's leaves (the scripts are shared with the five-volume
Enneads: one volume here, numbered from 0).

A page of the edition is numbered by its place in the PDF. The Internet Archive's PDFs leave out some leaves of the scan (a colour target, a
blank): its page-numbers file gives each PDF page's leaf, which numbers both the hOCR's pages and the page images.
"""
import json
from pathlib import Path

ORIG = Path(__file__).resolve().parent.parent / "original"
VOLUMES = {0: "Critique of Pure Reason (1929)"}
ITEMS = {0: "dli.ministry.14469"}


def _leaves(base):
    f = ORIG / f"{VOLUMES[base]} - Internet Archive page numbers.json"
    if not f.exists():
        return {}
    # this scan's PDF keeps every leaf, the first (leaf 0, which the page-numbers file leaves out) included: PDF page
    # p is leaf p - 1 (PDF 301 is leaf 300, printed page 274)
    leaves = [0] + [p["leafNum"] for p in json.loads(f.read_text())["pages"]]
    assert leaves == list(range(len(leaves))), "leaves not in sequence"
    return {i: leaf for i, leaf in enumerate(leaves, 1)}


LEAF_OF = {base: _leaves(base) for base in VOLUMES}
LEAF_OF = {base: m for base, m in LEAF_OF.items() if m}       # the volumes downloaded so far
PDF_OF = {base: {leaf: pdf for pdf, leaf in m.items()} for base, m in LEAF_OF.items()}


def volume(pdf):
    return pdf // 1000 * 1000
