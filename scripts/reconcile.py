#!/usr/bin/env python3
"""Make the edition's base text from six free readings of each page, by vote.

    python3 scripts/reconcile.py            # writes proofreading/reconciled.md and proofreading/open.md
    import reconcile; reconcile.page(120)   # one page: [(line tokens, base hOCR line or None)]

The book is in two volumes, each its own scan; a page is numbered by its volume's PDF page, plus 1000 in Volume II
(read_scan.py). Every copy of *The Philosophy of Plotinus* (Longmans, Green, 1918) is printed from the same plates, so every copy
reads the same words and breaks its lines at the same places. Each page has four readings: the Internet Archive's OCR of the scan
(its hOCR, which has each printed line's box and type size), Apple Vision's reading of the same scan
(proofreading/readings/vision-boxes/, from read_scan.py) and the Archive's OCR of one other copy of each volume
(original/witnesses/, each of one volume) with Vision's reading of each (proofreading/readings/vision-NAME/, from
read_witnesses.py). The scan's hOCR is the base. Each reading is cut into tokens (words, single punctuation marks
and line breaks) and aligned with the base; wherever any reading differs from it, the passage is decided by majority.
A passage is settled when one reading has at least three of the four votes and twice as many as the next. Where the vote is not
clear, scripts/settled.py records the reading of the scan, looked at by eye; one not yet looked at takes the leading
reading and is listed in proofreading/open.md.

Tokens are compared with quotation marks, apostrophes and dashes made alike (Vision does not tell ‘ from ’, nor
— from -). The words chosen are then spelt as a reading of the Archive's engine spells them, which does.
"""
import difflib
import html
import json
import re
import sys
from collections import Counter
from functools import lru_cache

import columns
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from settled import SETTLED, SETTLED_NOTES  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original"
from volumes import VOLUMES, LEAF_OF, PDF_OF, volume  # noqa: E402,F401
HOCR = {base: ORIG / f"{VOLUMES[base]} - Internet Archive hOCR.html" for base in LEAF_OF}
VISION = ROOT / "proofreading" / "readings" / "vision-boxes"
WIT = ORIG / "witnesses"
# PDF page = printed page + the offset (docs/plan.md): five spreads scanned twice (the second copy left out), and the
# leaf of pp. 392-393 not scanned (set from the Osmania copy)
OFFSETS = [(86, 19), (124, 21), (208, 23), (286, 25), (412, 27), (420, 29), (712, 27)]
ROMAN_OFFSET = {0: 5}                         # PDF 6 is p. i
DUPLICATES = {87, 88, 125, 126, 209, 210, 287, 288, 413, 414}
# Which volume each further copy is of: its pages are voted only with that volume's.
VOLUME_OF = {"in.ernet.dli.2015.207294": 0}
EARLY = set()                 # copies that do not vote
# The publisher's list of the translator's books (3), half-title (4), list of houses (7), title page (8), its verso
# (9), the Translator's Preface (10-13, pp. v-viii), the Table of Contents (14-18, pp. ix-xiii), the first edition's
# title page in replica (20, p. 1), the second edition's title page (22, p. 3), the motto (23, p. 4), the dedication
# (24, p. 5), the Critique (26-696, pp. 7-669), the Index (698-708, pp. 671-681); the publisher's lists (710-711)
# are left out.
BLANK = {19, 21, 25, 35, 57, 59, 83, 599, 697, 709}
PAGES = [p for p in [4, 8, 9, *range(10, 709)] if p not in BLANK | DUPLICATES]
CONTENTS = {14, 15, 16, 17, 18}
INDEX = set(range(698, 709))
# The margins hold Kant's page references (A 257, B 313): scripts/margins.py reads them; here only the column is read
NO_MARGIN = {4, 8, 9, 20, 22, 23, *range(10, 19), *INDEX}   # pages with no references in the margin
# The first page of each part: its heading is kept
OPENERS = {4, 8, 9, 10, 14, 20, 22, 23, 24, 26, 36, 58, 60, 82, 84, 113, 123, 127, 143, 152, 174, 199, 203, 213, 282, 303,
           324, 335, 354, 395, 411, 512, 598, 600, 648, 680, 693, 698}
# The Antinomy's pages, set in two columns (Thesis and Antithesis; the Observations on each): scripts/columns.py
# puts each reading in reading order, block by block, the left column before the right
COLUMNS = set(range(424, 449)) | set(range(698, 709))      # and the Index, in two columns
COLUMN_LEAVES = {"in.ernet.dli.2015.207294": [(417, 441), (691, 701)]}      # the other copy's leaves of them
# A page whose head is followed by a chapter's heading: only the head's one line is furniture
HEAD_THEN_HEADING = set()
# A page whose running head the rules miss (its reference read as letters): its first line is the head
HEAD_LINE = set()
NL = "\n"

TOKEN = re.compile(r"[A-Za-z0-9\u00C0-\u024F\u0370-\u03FF\u1F00-\u1FFF]+|\S")
KEYS = str.maketrans({"‘": "'", "’": "'", "`": "'", "´": "'", "“": '"', "”": '"', "„": '"', "—": "-", "–": "-",
                      "ı": "i", "»": '"', "«": '"'})


# Spellings the Archive's engine flattens, as found on the scan: {engine reading: printed word}.
SPELLING = {}
PLURAL = set()


def key(t):
    return SPELLING.get(t, t).translate(KEYS)


def tokens(lines):
    """Lines of text -> surface tokens, with NL after each line."""
    out = []
    for l in lines:
        l = l.replace("¬", "-").replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff").replace("ﬃ", "ffi").replace("ﬄ", "ffl")
        out += TOKEN.findall(l)
        out.append(NL)
    return out


def printed_page(pdf):
    if pdf < 20:
        return pdf - ROMAN_OFFSET[0]          # a roman page: its number as a figure (6 is p. i)
    return pdf - next(off for last, off in OFFSETS if pdf <= last)


def column(lines, width):
    """(left, right) of a page's column, from its full-width lines: [(x0, x1)] in any units, width the page's."""
    if len(lines) < 4:
        return None
    widths = sorted(x1 - x0 for x0, x1 in lines)
    widest = widths[int(0.9 * (len(widths) - 1))]      # not the widest: a line run together with a note is wider
    if widest < 0.3 * width:
        return None
    full = [(x0, x1) for x0, x1 in lines if x1 - x0 >= 0.85 * widest]
    x0s, x1s = sorted(x0 for x0, _ in full), sorted(x1 for _, x1 in full)
    # the outer quartiles: on a page of two columns (the index) they span both, and nothing is cut
    return x0s[len(x0s) // 4], x1s[(3 * len(x1s)) // 4]


def in_column(x0, x1, col, width):
    """A word or line is in the column if its middle is: not the marginal notes, nor specks in the margins. (The gap
    between the column and a note can be narrower than the noise in the column's edge, so the middle decides.)"""
    if col is None:
        return True
    return col[0] - 0.002 * width <= (x0 + x1) / 2 <= col[1] + 0.002 * width


def in_part(x0, x1, col, width, part):
    """In the column (part "body") or in a margin (part "margin")."""
    inside = in_column(x0, x1, col, width)
    return inside if part == "body" else (col is not None and not inside)


# The running heads: the page number and the book's title on the left-hand page, the section's title and the page
# number on the right (right_head)
HEADS = {"KANT’S CRITIQUE OF PURE REASON", "TRANSLATOR’S PREFACE", "TABLE OF CONTENTS", "INDEX",
         "ANALOGIES OF EXPERIENCE", "ANALYTIC OF CONCEPTS", "ANALYTIC OF PRINCIPLES", "ANTICIPATIONS OF PERCEPTION",
         "ANTINOMY OF PURE REASON", "ARCHITECTONIC OF PURE REASON", "AXIOMS OF INTUITION", "CHAPTER II",
         "CONCEPTS OF REFLECTION", "CRITIQUE OF ALL THEOLOGY", "DEDUCTION OF THE PURE CONCEPTS OF THE",
         "FIRST ANALOGY", "FIRST ANTINOMY", "FOURTH ANTINOMY", "IDEAL OF PURE REASON", "IDEAS IN GENERAL",
         "ILLUSION IN TRANSCENDENTAL PROOFS", "IMPOSSIBILITY OF COSMOLOGICAL PROOFS", "IMPOSSIBILITY OF ONTOLOGICAL PROOF",
         "INTRODUCTION", "NATURAL DIALECTIC OF HUMAN REASON", "PARALOGISMS OF PURE REASON (A)",
         "PARALOGISMS OF PURE REASON (B)", "PHENOMENA AND NOUMENA", "PHYSICO-THEOLOGICAL PROOF IMPOSSIBLE",
         "POSTULATES OF EMPIRICAL THOUGHT", "PREFACE TO FIRST EDITION", "PREFACE TO SECOND EDITION",
         "PRINCIPLES OF PURE UNDERSTANDING", "REFUTATION OF IDEALISM", "REGULATIVE EMPLOYMENT OF THE IDEAS",
         "SCHEMATISM", "SECOND ANALOGY", "SECOND ANTINOMY", "SPACE AND TIME", "TABLE OF CATEGORIES",
         "TABLE OF JUDGMENTS", "THE CANON OF PURE REASON", "THE DISCIPLINE OF PURE REASON", "THE HISTORY OF PURE REASON",
         "THE TRANSCENDENTAL DIALECTIC", "THE TRANSCENDENTAL DOCTRINE OF METHOD", "THE TRANSCENDENTAL IDEAS",
         "THIRD ANALOGY", "THIRD ANTINOMY", "TIME", "TRANSCENDENTAL AESTHETIC", "TRANSCENDENTAL ANALYTIC",
         "TRANSCENDENTAL DEDUCTION (A)", "TRANSCENDENTAL DEDUCTION (B)", "TRANSCENDENTAL DOCTRINE OF JUDGMENT",
         "TRANSCENDENTAL LOGIC", "KANTS", "KANT'S", "(A)", "(B)"}
HEAD_WORDS = {w for h in HEADS for w in h.replace(",", "").replace("-", " ").split()} | {"CHAP", "ICHAP", "LCHAP", "JCHAP", "VOL"}
SECTION_REF = r"[\[(|lI1]?\s?\d{3,4}\s?[A-Z]{0,2}\s?[\])|J1lI]?"
PAGE_NUM = r"[\dIlO]{1,3}|[ivxlcIVXLC]{1,8}"


def head_like(line, printed, opener=False):
    """A running head, or a piece of one: what is left when the section numbers in brackets and the page number are
    taken out is nothing, a chapter's title, APPENDICES or TO CHAPTER VI (on a chapter's first page, only the section
    number and the page number: its heading is kept)."""
    s = re.sub(r"\s+", " ", line).strip()
    if not s:
        return True
    if "§" in s:                               # a numbered section's heading ("§ 7")
        return False
    rest = re.sub(rf"(^|\s){SECTION_REF}(?=\s|$)", " ", " " + s + " ")
    rest = re.sub(rf"(^|\s)({PAGE_NUM})(?=\s|$)", " ", rest)
    rest = re.sub(r"[\s.,:;?•·—_\[\]|*°\"“”-]+", " ", rest).strip()
    if not rest:
        return bool(re.search(r"\d|^[ivxlcIVXLC]+$", s)) or len(s) <= 3
    if opener:
        return False
    # the page number misread as letters ("io6", "no", "5o"), beside a title
    rest = re.sub(r"(^|\s)['‘’]+", " ", rest)            # a speck before the page number
    rest = re.sub(r"(^|\s)[\dIlOoizrnSsgq]{1,4}(?=\s|$)", " ", rest).strip()
    rest = re.sub(r"(?<=[A-Z])CHAP\b", " CHAP", rest)
    rest = re.sub(r"\bADDITIONAL CHAPTER\b", "ADDITIONAL", rest)     # the one head with CHAPTER in it       # the title run together with "CHAP."
    words = [w for w in rest.split() if re.search(r"[A-Za-z0-9]", w)]     # not a speck read as a sign
    return all(head_word(w) or re.fullmatch(r"[IVXLivxlı1]{1,5}[J1I]?", w) for w in words)


def head_word(w):
    """A word of a running head, or one misread by a letter or two (PLOTINDS, ABSOLDTE)."""
    w = w.upper()
    return w in HEAD_WORDS or len(w) >= 5 and any(
        len(h) == len(w) and sum(a != b for a, b in zip(h, w)) <= 1 for h in HEAD_WORDS)


def right_head(line):
    """A right-hand page's running head: the treatise's reference (III. 1. 3]), its subject in capitals, and the
    page number, as "III. 1. 3] FATE 3" or "PORPHYRY 3" or "TERMINOLOGY: MATTER AND MORALITY 123"."""
    s = re.sub(r"\s+", " ", line).strip()
    m = re.match(r"^(.*?)\s([\dIlOoSgz]{1,3})[.,]?$", s)
    loose = re.match(r"^(.*?)\s(\S{1,4}(?: %)?)$", s)        # the page number misread as letters ("ai", "qo")
    if not m and not loose:
        return False
    rest = (m or loose).group(1)
    cut = max(rest.rfind("]", 0, 17), rest.rfind(")", 0, 17))        # the reference, however misread
    if not m and cut < 0:
        return False
    rest = rest[cut + 1:]
    letters = [c for c in rest if c.isalpha()]
    return len(letters) >= 3 and sum(c.isupper() for c in letters) >= 0.7 * len(letters)


def strip_furniture(lines, printed, pdf=None):
    lines = list(lines)
    opener = pdf in OPENERS
    if pdf in HEAD_THEN_HEADING:
        return lines[1:]
    if lines and pdf in HEAD_LINE:
        lines.pop(0)
    elif lines and not opener and right_head(lines[0]):
        lines.pop(0)
    for _ in range(5):                         # the head can come as up to five lines (number, title, number)
        if lines and head_like(lines[0], printed, opener):
            lines.pop(0)
        else:
            break
    while lines and re.fullmatch(r"\W*([0-9]{1,3}|[ivxl]{1,6})\W*", lines[-1].strip()):
        lines.pop()                            # the page number at the foot of a chapter's first page
    return lines


def two_columns(path, base, leaf):
    """Is this leaf of this hOCR one of the Antinomy's two-column pages? (the scan's by its page, the other copy's
    by its leaves near them: columns.columnize finds whether each is set in two)"""
    if path in HOCR.values():
        return base + PDF_OF[base].get(leaf, -1) in COLUMNS
    return any(lo <= leaf <= hi for lo, hi in COLUMN_LEAVES.get(path.name.split(" ")[0], []))


def vision_columns(path):
    """Vision's reading of a two-column page block by block (scripts/read_words.py), in reading order."""
    return [t if columns.is_marker(t) else drop_edge_refs(t)
            for t in path.read_text(encoding="utf-8").splitlines() if t.strip()]


@lru_cache(None)
def hocr_pages(path, base=0, margins=True, part="body"):
    """hOCR -> {base + leaf: [(line text, line bbox, x_size)]}, the words in the margins (notes, specks) left out; or,
    part "margin", only those words, each line's in a line of its own."""
    pages = path.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]
    out = {}
    for leaf, p in enumerate(pages):
        W = int(re.search(r"bbox \d+ \d+ (\d+) \d+", p).group(1))
        raw = []
        for m in re.finditer(r'(?s)class="ocr_line"[^>]*title="([^"]*)"(.*?)(?=class="ocr_line"|$)', p):
            words = [(tuple(int(x) for x in b.split()), html.unescape(w)) for b, w in
                     re.findall(r'class="ocrx_word"[^>]*title="bbox (\d+ \d+ \d+ \d+)[^"]*"[^>]*>([^<]*)<', m.group(2))]
            words = [(b, w) for b, w in words if w.strip()]
            if not words:
                continue
            size = re.search(r"x_size ([\d.]+)", m.group(1))
            raw.append((words, float(size.group(1)) if size else 0.0))
        col = column([(ws[0][0][0], ws[-1][0][2]) for ws, _ in raw], W) \
            if margins and base + leaf not in NO_MARGIN else None
        ls = []
        if part == "body" and two_columns(path, base, leaf):
            kept = [([(b, w) for b, w in ws if in_part(b[0], b[2], col, W, part)], size) for ws, size in raw]
            for text, bbox, size, _ in columns.columnize(kept, W, known=True):
                ls.append((text if columns.is_marker(text) else drop_edge_refs(text), bbox, size))
            out[base + leaf] = [l for l in ls if l[0].strip()]
            continue
        for ws, size in raw:
            ws = [(b, w) for b, w in ws if in_part(b[0], b[2], col, W, part)]
            if ws:
                bbox = (min(b[0] for b, _ in ws), min(b[1] for b, _ in ws), max(b[2] for b, _ in ws),
                        max(b[3] for b, _ in ws))
                text = " ".join(w for _, w in ws)
                ls.append((drop_edge_refs(text) if part == "body" else text, bbox, size))
        out[base + leaf] = [l for l in ls if l[0].strip()]
    return out


@lru_cache(None)
def base_pages(part="body"):
    out = {}
    for base, path in HOCR.items():
        out.update({base + PDF_OF[base][k - base]: ls for k, ls in hocr_pages(path, base, part=part).items()
                    if k - base in PDF_OF[base]})
    return out


# Kant's page in the margin, A for the first edition's and B for the second's ("A 257", "B xv."): Vision runs it into
# the line it stands beside
MARGIN_REF = r"[{(\\|\[]?[AB] ?(?:[0-9IlOoSgziзбоІ]{1,3}|[xvil]{1,6})\.?"
# The margins are read by scripts/margins.py, not voted here. A reference at a line's edge has a figure in it ("All",
# "all" are words, not A 11)
VOTE_MARGINS = False
EDGE_REF_START = re.compile(r"^[{(\[|\\]?\s?(?:[AaBВА8$฿]\s?(?=[0-9IlOoSgziзбоІ]{0,2}[0-9зб])[0-9IlOoSgziзбоІ]{1,3}[.,]?\s?[)}\]|J]?"
                            r"|(?:[1-9] )?[0-9]{2,3}\s?[)}\]|J])\s+(?=[\w“‘\"'(\[—-])")
EDGE_REF_END = re.compile(r"(?<=\S)\s+[{(\[|\\]?[AВАB]\s?(?=[0-9IlOoSgziзбоІy]{0,2}[0-9зб])[0-9IlOoSgziзбоІy]{1,3}\.?$")


def drop_edge_refs(text):
    """A line with a marginal reference run into it (Vision does this, and the hOCR of the other copy) -> the line;
    a line that is only references (a braced pair beside a heading, read as a line of its own) -> nothing."""
    bare = text.translate(LOOKALIKE_REF).strip()
    if re.fullmatch(r"(?:[{(\[|\\$:.,;'‘’\"!}]*\s*[AB8$бвВАд36]?\s?[0-9IlOoSgzi]{2,3}\s*[)}\]|J!.,;:'’]*\s*){1,2}", bare) \
            and re.search(r"\d", bare) and not re.fullmatch(r"[0-9]{1,3}", bare):
        return ""
    t = EDGE_REF_END.sub("", text)
    if t != text and re.search(r"\b(?:in|cf\.|see|of|and|to)$", t, re.I):
        t = text                    # a reference in the text ("cf. B 135"): kept
    m = EDGE_REF_START.match(t)
    if m and not re.match(r"[AB] \d+\s*(?:and|ff|n)\b", t):
        t = t[m.end():]
    return t


LOOKALIKE_REF = str.maketrans({"А": "A", "В": "B", "з": "3", "б": "6", "о": "o", "І": "I", "З": "3", "О": "O", "х": "x", "і": "i", "ї": "i", "í": "i"})


def margin_refs(rows):
    """Vision's lines with the marginal page references taken off: [(box, text, [refs])]."""
    col = column([(b[0], b[2]) for b, _ in rows], 1.0)
    out = []
    for b, t in rows:
        refs = []
        t0, t = t, t.translate(LOOKALIKE_REF) if re.search(r"[А-яІ]", t) else t
        if col and b[2] > col[1] + 0.02:
            m = re.search(rf"\s+({MARGIN_REF})$", t)
            if m:
                refs.append(m.group(1))
                t = t[:m.start()]
        if col and b[0] < col[0] - 0.02:
            m = re.match(rf"({MARGIN_REF})\s+", t)
            if m:
                refs.append(m.group(1))
                t = t[m.end():]
        out.append((b, t if refs else t0, refs))
    return out


def vision_body(rows, part="body"):
    """Vision's lines [(box, text)] in fractions of the page -> the texts of those in the column (or in a margin)."""
    col = column([(b[0], b[2]) for b, _ in rows], 1.0)
    if part == "body":
        return [drop_edge_refs(t) for b, t, _ in margin_refs(rows) if in_part(b[0], b[2], col, 1.0, part)]
    return [t for b, t in rows if in_part(b[0], b[2], col, 1.0, part)]


def vision_rows_of(path):
    rows = []
    for l in path.read_text(encoding="utf-8").splitlines():
        if "\t" in l:
            b, t = l.split("\t", 1)
            rows.append((tuple(float(x) for x in b.split()), t))
    return rows


@lru_cache(None)
def witnesses(part="body"):
    """[(name, {leaf: [line text]}, usual leaf offset)] for the other copies: each copy's hOCR, and Vision's reading of
    the same copy where there is one. The offset is only where to start looking: a copy's plates and missing leaves
    shift it here and there, so leaf_for() picks the leaf by its words."""
    out = []
    for f in sorted(WIT.glob("* hOCR.html")):
        nums = json.loads(f.with_name(f.name.replace(" hOCR.html", " page numbers.json")).read_text())["pages"]
        off = Counter(p["leafNum"] - int(p["pageNumber"]) for p in nums if p["pageNumber"].isdigit()).most_common(1)[0][0]
        name = f.name.split(" ")[0]
        if name in EARLY:
            continue
        vol = VOLUME_OF[name]
        out.append((name, {leaf: [l[0] for l in ls] for leaf, ls in hocr_pages(f, part=part).items()}, off, vol))
        vis = ROOT / "proofreading" / "readings" / f"vision-{name}"
        if vis.is_dir():                       # Vision's reading of the same copy: another engine, another vote
            cols = ROOT / "proofreading" / "readings" / f"vision-columns-{name}"
            out.append((name + "/vision", {int(t.stem): vision_columns(cols / f"{t.stem}.txt")
                                           if part == "body" and (cols / f"{t.stem}.txt").exists()
                                           else vision_body(vision_rows_of(t), part)
                                           for t in vis.glob("*.tsv")}, off, vol))
    # copies with no OCR of their own (no hOCR on the Internet Archive): Apple Vision's reading is their one vote
    for name, vol in VOLUME_OF.items():
        vis = ROOT / "proofreading" / "readings" / f"vision-{name}"
        if (WIT / f"{name} hOCR.html").exists() or not vis.is_dir():
            continue
        leaves = {int(t.stem): vision_body(vision_rows_of(t), part) for t in vis.glob("*.tsv")}
        out.append((name + "/vision", leaves, vision_offset(leaves, vol), vol))
    return out


def vision_offset(leaves, vol):
    """A copy's usual leaf offset (leaf - printed page), found by matching some pages of the scan against every leaf."""
    words = {leaf: {w for l in ls for w in TOKEN.findall(l) if len(w) > 3} for leaf, ls in leaves.items()}
    offs = Counter()
    for pdf in [p for p in PAGES if volume(p) == vol][40::40]:
        bw = {w for l in base_pages()[pdf] for w in TOKEN.findall(l[0]) if len(w) > 3}
        leaf = max(words, key=lambda k: len(bw & words[k]))
        offs[leaf - printed_page(pdf)] += 1
    return offs.most_common(1)[0][0]


def leaf_for(leaves, off, printed, base_words):
    """The leaf of a copy that prints this page: of the leaves near where it should be, the one sharing most words
    with the scan's page (None if none shares half of them)."""
    best, score = None, 0.0
    bw = set(base_words)
    for leaf in range(printed + off - 4, printed + off + 5):
        ws = {w for l in leaves.get(leaf, []) for w in TOKEN.findall(l) if len(w) > 3}
        s = len(bw & ws) / (len(bw) or 1)
        if s > score:
            best, score = leaf, s
    return best if score >= 0.5 else None


def vision_rows(pdf):
    """Vision's lines of the scan's page, [(box, text)], boxes in fractions of the page."""
    return vision_rows_of(VISION / f"{pdf:04d}.tsv")


def vision_lines(pdf, part="body"):
    rows = vision_rows(pdf)
    if pdf in NO_MARGIN:
        return [t for _, t in rows] if part == "body" else []
    cols = ROOT / "proofreading" / "readings" / "vision-columns" / f"{pdf:04d}.txt"
    if part == "body" and pdf in COLUMNS and cols.exists():
        return vision_columns(cols)
    if part == "body":
        return [t for t in vision_body(rows, part) if t.strip()]
    return vision_body(rows, part)


def read_window(ops, other, i1, i2):
    """The tokens another reading has for base[i1:i2], or None if an edit straddles the window's edge."""
    out = []
    for op, a1, a2, b1, b2 in ops:
        if a2 < i1 or a2 == i1 and a1 < a2:
            continue
        if a1 > i2 or a1 == i2 and a1 < a2:
            break
        if op == "equal":
            s, e = max(a1, i1), min(a2, i2)
            out += other[b1 + s - a1:b1 + e - a1]
        elif i1 <= a1 and a2 <= i2:
            out += other[b1:b2]
        else:
            return None
    return out


@lru_cache(None)
def vocabulary():
    """Words the Archive's OCR of the scan and Vision each read at least twice somewhere in the book."""
    a, b = Counter(), Counter()
    for pdf in PAGES:
        a.update(key(t) for l in base_pages()[pdf] for t in TOKEN.findall(l[0]))
        b.update(key(t) for t in tokens(vision_lines(pdf)))
    return {w for w in a if a[w] >= 2 and b[w] >= 2}


MARKISH = set("*°®•x\"'>=?+¢§ºª©™!^t") | {"**", "*°", "°*"}
ROMAN = re.compile(r"(x{0,3})(ix|iv|v?i{0,3})")


def by_rule(votes):
    """Readings that differ only where one has a figure and the others a stray mark (or nothing): a note mark, which
    the Archive's engine reads as * ° ®, take the figure. Readings that differ only in a numeral in brackets take the
    roman one ("(ii)", not "(11)" or "(il)")."""
    ranked = [k for k, n in votes.most_common() if n >= 2] or [k for k, _ in votes.most_common()]
    split = {k: k.split(" ") for k in ranked}
    figs = [k for k in ranked if any(t.isdigit() and len(t) <= 2 for t in split[k])]
    def unglue(t):                                   # "1Cf", "2In": a figure printed close to the word after it
        m = re.fullmatch(r"\d{1,2}([A-Z][a-z]*)", t)
        return m.group(1) if m else t
    bare = {k: [unglue(t) for t in split[k] if t not in MARKISH and not (t.isdigit() and len(t) <= 2)] for k in ranked}
    figs = [k for k in ranked if any(t.isdigit() and len(t) <= 2 or re.fullmatch(r"\d{1,2}[A-Z][a-z]*", t)
                                     for t in split[k])]
    for k in figs:
        rest = [t for t in split[k] if not (t.isdigit() and len(t) <= 2)]
        if all(bare[o] == rest for o in ranked if o not in figs):
            return k
    if figs and all(bare[k] == bare[ranked[0]] for k in ranked):
        return figs[0]               # the figure with most votes; notes.py numbers every mark from its place anyway
    for k in ranked:
        ts = split[k]
        for i in range(1, len(ts) - 1):
            if ts[i - 1] == "(" and ts[i + 1] == ")" and ts[i] and ROMAN.fullmatch(ts[i]):
                pat = ts[:i] + ts[i + 1:]
                if all(len(split[o]) == len(ts) and split[o][:i] + split[o][i + 1:] == pat and
                       re.fullmatch(r"[ivxl1Il|tjy]+", split[o][i]) for o in ranked):
                    return k
    return None


ACCENTED = re.compile(r"[^\x00-\x7f‘’“”—–]")


def by_accent(votes, vis):
    """Vision's reading, where it has an accented letter (ü, ö, ä, é …) and differs from another reading with two votes or
    more only at those letters: the Archive's engine drops accents ("fihlt", "religiése" for "fühlt", "religiöse")."""
    if not vis or not ACCENTED.search(vis):
        return None
    for k, n in votes.items():
        if k == vis:
            continue
        ops = difflib.SequenceMatcher(None, vis, k, autojunk=False).get_opcodes()
        diffs = [(vis[a1:a2], k[b1:b2]) for op, a1, a2, b1, b2 in ops if op != "equal"]
        if diffs and all(a and ACCENTED.search(a) and len(a) <= 2 and len(b) <= 3 for a, b in diffs):
            return vis
    return None


def by_lines(votes, bk):
    """The base reading, where the readings with two votes or more differ from it only in line breaks: Vision breaks a
    printed line in two at a wide space (after a stop or a colon), while the Archive's engine reads each line with its
    box, so where its breaks are disputed it is the one to follow."""
    plain = lambda k: [t for t in k.split(" ") if t and t != NL]
    leaders = [k for k, n in votes.items() if n >= 2]
    if bk in votes and leaders and all(plain(k) == plain(bk) for k in leaders):
        return bk
    if bk in votes and not leaders and all(plain(k) == plain(bk) for k in votes):   # one vote each: breaks only
        return bk
    return None


FIGURE_LIKE = str.maketrans({"I": "1", "i": "1", "l": "1", "|": "1", "\\": "1", "o": "0", "O": "0", "z": "2",
                             "g": "9", "S": "8", "$": "5"})
ORDINAL_WORDS = {"ist": "1st", "Ist": "1st", "nth": "11th", "rith": "11th", "roth": "10th", "loth": "10th"}


def figures(k):
    """A reading with its old-style figures read as figures: the book's figures (1 like I, 0 like o, 9 like g) are
    read as letters ("i6th", "188g", "zoth"). A token is taken for a number if it has a figure in it, or is an
    ordinal; a figure split from its ordinal ("20 th", "1 6th") is joined. None if a token is left half letters."""
    ts = [t for t in k.split(" ")]
    out = []
    for t in ts:
        if t in ORDINAL_WORDS:
            t = ORDINAL_WORDS[t]
        elif re.search(r"\d", t) and re.fullmatch(r"[\dIilo|OzgS$\\]+(st|nd|rd|th)?", t):
            m = re.fullmatch(r"(.*?)(st|nd|rd|th)?", t)
            t = m.group(1).translate(FIGURE_LIKE) + (m.group(2) or "")
        elif re.fullmatch(r"[Iilo|OzgS]+th", t):
            t = t[:-2].translate(FIGURE_LIKE) + "th"
        if out and re.fullmatch(r"\d+", out[-1]) and re.fullmatch(r"\d*(st|nd|rd|th)", t):
            out[-1] += t
            continue
        out.append(t)
    return " ".join(out)


def by_figures(votes):
    """Readings that agree once the old-style figures are read as figures: that reading, if its numbers are whole
    numbers (and ordinals with the right ending), and it has three votes and twice the next."""
    tally = Counter()
    for k, n in votes.items():
        tally[figures(k)] += n
    (top, n), *rest = tally.most_common()
    if n < 3 or rest and n < 2 * rest[0][1] or top in votes and votes[top] == n and len(tally) == len(votes):
        return None
    for t in top.split(" "):
        m = re.fullmatch(r"(\d+)(st|nd|rd|th)", t)
        if m:
            num, suf = int(m.group(1)), m.group(2)
            want = "th" if 10 <= num % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(num % 10, "th")
            if suf != want:
                return None
        elif re.search(r"\d", t) and not re.fullmatch(r"\d+", t):
            return None
    return top


def by_case(votes):
    """Readings that differ only in capitals (a name in small capitals, a signature): the one in capitals, which the
    book's small capitals are, if it has two votes or more."""
    forms = {k.upper() for k in votes}
    if len(forms) != 1:
        return None
    caps = [k for k, n in votes.items() if n >= 2 and k == k.upper()]
    return caps[0] if caps else None


def by_dash(votes):
    """Vision drops the book's em dash and runs the words together ("chapterthat", "strictnessis"): a reading with the
    dash ("chapter - that") against one with the two words run together takes the dash."""
    ks = list(votes)
    for k in sorted(ks, key=lambda k: -votes[k]):
        if " - " not in k:
            continue
        glued = re.sub(r" - ", "", k)
        if all(o == k or o.replace(" ", "") == k.replace(" ", "").replace("-", "") or
               re.sub(r" - ", " ", o) == re.sub(r" - ", " ", k) or o == glued for o in ks):
            return k
    return None


def by_pronoun(votes):
    """Readings that differ only in "1" for the pronoun "I" before a word in lower case ("have 1 observed"): "I"."""
    ks = list(votes)
    for k in ks:
        ts = k.split(" ")
        if not any(t == "I" and i + 1 < len(ts) and re.match(r"[a-z]", ts[i + 1]) for i, t in enumerate(ts)):
            continue
        if all(o == k or o.split(" ") == ["1" if t == "I" else t for t in ts] for o in ks):
            return k
    return None


def by_lost_dash(votes):
    """The leading reading runs two words together where another has a dash between them
    ("chapterthat" against "chapter - that"): the dash was printed and lost. Take that reading."""
    top = max(votes, key=votes.get)
    if " - " in top: return None
    for o in sorted(votes, key=lambda k: -votes[k]):
        if " - " in o and o.replace(" - ", "") == top:
            return o
    return None


def by_dropped_words(votes, pages):
    """Two readings tie, and one is the other with whole words added at a line's end or start
    ("bed, had heard ⏎" against "bed, had ⏎"): one reading dropped the words, which are printed.
    A single letter added is not enough (it is more often a speck read as a letter), and the words
    must be missing from some reading's whole page: words found on every page were moved, not dropped."""
    ks = sorted(votes, key=lambda k: -votes[k])
    if len(ks) != 2 or votes[ks[0]] != votes[ks[1]]: return None
    a, b = sorted(ks, key=lambda k: -len(k.split(" ")))
    ta, tb = a.split(" "), b.split(" ")
    for i in range(len(ta) - len(tb) + 1):
        extra = ta[i:i + len(ta) - len(tb)]
        if ta[:i] + ta[i + len(extra):] == tb:
            words = [t for t in extra if t not in (NL, ".", ",", ";", ":")]
            phrase = " " + " ".join(words) + " "
            if words and any(phrase not in p for p in pages) and all(re.fullmatch(r"[A-Za-z][a-z]*", t) for t in words) and max(map(len, words)) >= 2 \
                    and (i + len(extra) == len(ta) or ta[i + len(extra)] == NL or i == 0 or ta[i - 1] == NL):
                return a
    return None


def by_abbreviation(votes):
    """Two readings differ only in a comma read for the full point of an abbreviation
    ("Chap , xv" against "Chap . xv", "per cent , of") or in dropping it before a comma ("C ," against "C . ,"):
    the full point is printed."""
    ks = list(votes)
    if len(ks) != 2: return None
    for a, b in (ks, ks[::-1]):
        if re.sub(r"\b(Chap|cent|Vol|viz|Mr|Mrs|Dr|St|Rev|ed|p|pp) \.", r"\1 ,", a) == b and a != b:
            return a
        if re.sub(r"\b([A-Z]) \. ,", r"\1 ,", a) == b and a != b:
            return a
    return None


def by_small_caps(votes):
    """Two readings differ only in letter case and line breaks, one setting a name in capitals
    ("⏎ " JOHN CARSLAKE ." against "" John Carslake ."): a signature in small capitals, on a line of its own.
    Take the capitals, whose words are wholly upper case, and the line breaks."""
    ks = list(votes)
    if len(ks) != 2: return None
    bare = lambda k: [t for t in k.split(" ") if t != NL]
    a, b = ks
    if [t.lower() for t in bare(a)] != [t.lower() for t in bare(b)] or a == b: return None
    for up, low in ((a, b), (b, a)):
        diff = [(u, l) for u, l in zip(bare(up), bare(low)) if u != l]
        if diff and all(u.isupper() and len(u) > 1 for u, l in diff) and up.count(NL) >= low.count(NL):
            return up
    return None


SYNOPSES = set(range(15, 39)) | set(range(1011, 1027))


def by_leaders(votes, pdf):
    """In the Synopses, readings that differ only in the dotted leaders before a page number, or in a line break the
    readings put there: the one with the leaders and without the break, as printed."""
    if pdf not in SYNOPSES:
        return None
    bare = lambda k: [t for t in k.split(" ") if t not in (".", "\n", "•", "") and t != NL]
    ks = list(votes)
    if len({tuple(bare(k)) for k in ks}) != 1:
        return None
    return max(ks, key=lambda k: (k.count(" . ") + k.startswith(". "), -k.count(NL), votes[k]))


def by_vocabulary(votes):
    """Among readings with two votes or more, the one whose words are all known words, if just one is."""
    voc = vocabulary()
    ok = [k for k, n in votes.items() if n >= 2 and all(not t.isalnum() or t in voc for t in k.split(" "))]
    return ok[0] if len(ok) == 1 else None


WORDS_FILE = Path("/usr/share/dict/words")


@lru_cache(None)
def word_list():
    return {w.strip().lower() for w in WORDS_FILE.read_text(encoding="utf-8").splitlines()} if WORDS_FILE.exists() else set()


def real_word(t):
    """A word of the book or of the dictionary (with the common endings), or a number."""
    if not re.search(r"[A-Za-z]", t):
        return True
    w = t.lower()
    if t in vocabulary() or w in word_list():
        return True
    return any(w.endswith(x) and (w[:-len(x)] in word_list() or w[:-len(x)] + "e" in word_list())
               for x in ("s", "es", "ed", "d", "ing", "ly", "er", "ness", "ment", "al"))


def by_quotes(votes, vis):
    """Readings that differ only in quotation marks: the book sets double quotation marks, which the Archive's engine
    often reads as one or two single ones (' or ' '): the reading with the double marks. Section numbers on a line of
    their own (layout.py takes them from Vision's reading) and a gathering's letter at the foot (dropped) likewise."""
    if any(n >= 2 for n in votes.values()) or len(votes) < 2:
        return None
    words = lambda k: [t for t in k.split(" ") if t and t not in ("'", '"', "‘", "’", "“", "”")]
    if len({tuple(words(k)) for k in votes}) == 1:
        return max(votes, key=lambda k: (k.count('"'), -k.count("'")))
    num = re.compile(r"(?:\n )?\S{1,3} [.,:;] ?(?:\n)?")
    if vis in votes and all(num.fullmatch(k.strip()) for k in votes):
        return vis
    # a section's number on a line of its own, which Vision reads and the other gives as a speck or drops
    secnum = re.compile(r"(?:^|\n) [\dIilOoSgzбІ ]{1,4} [.•-] (?=\n|$)")
    bare = lambda k: re.sub(r"\s+", " ", re.sub(r"(?:^|\n) \S{1,4}(?: [.,:;!•-])? (?=\n|$)", " ", " " + k + " ").lower()).strip()
    if len({bare(k) for k in votes}) == 1:
        if vis in votes and len(secnum.findall(" " + vis + " ")) == 1:
            return vis
        numbered = [k for k in votes if len(secnum.findall(" " + k + " ")) == 1]
        if len(numbered) == 1:
            return numbered[0]               # the one reading that has the number
    gathering = lambda k: re.sub(r"(^|\n) [A-Z] (?=\n)", r"\1", " " + k + " ").strip()
    if len({gathering(k) for k in votes}) == 1:
        return min(votes, key=len)
    return None


MARK_TOKEN = re.compile(r"[*^®•+%#&}{°'\"‘’“”!?|\\]|[1-9]|i|l|I")
CLEAR_MARK = re.compile(r"[*^®•+%#&}{°]|[1-9]")


def unmark(k):
    """A reading's tokens with the note marks taken out, and where each was: (tokens, [index of the mark])."""
    toks, marks = [], []
    for t in k.split(" "):
        m = re.fullmatch(r"([A-Za-zÀ-ÿ]{2,})([1-9'’])", t)      # a figure read close to its word ("upon1")
        g = re.fullmatch(r"([A-Za-zÀ-ÿ]{2,})([tlI!*])", t)       # or read as a letter ("givent", "perceivel")
        if g and real_word(g.group(1)) and not real_word(t):
            m = g
        if m:
            toks.append(m.group(1))
            marks.append(len(toks))
        elif MARK_TOKEN.fullmatch(t) and toks and toks[-1] != NL or t in "*^®•" and t:
            marks.append(len(toks))
        else:
            toks.append(t)
    return toks, marks


def by_mark(votes):
    """The readings differ only in a reference mark to a note, a superior figure each reads its own way (', !, ^, ®,
    1, or nothing): where two or more readings have a mark, a mark ("^": scripts/notes.py numbers it) stands."""
    parsed = {k: unmark(k) for k in votes}
    bodies = {tuple(t) for t, _ in parsed.values()}
    if len(bodies) != 1:
        return None
    toks = list(next(iter(bodies)))
    at = Counter()
    for k, (_, marks) in parsed.items():
        for i in set(marks):
            at[i] += votes[k]
    places = [i for i, n in at.items() if n >= 2]
    if not places:
        return None
    marked = [t for k in votes for t in k.split(" ") if t not in toks]
    if len(set(marked)) < 2 and not any(CLEAR_MARK.fullmatch(t) for t in marked):
        return None               # the same quotation mark in each reading that has one: a quotation mark, or a mark?
    for i in sorted(places, reverse=True):
        toks.insert(i, "^")
    return " ".join(toks)


def by_section(votes):
    """A numbered section's heading ("§ 7", with its note mark "§ 7¹", which Vision runs into the number: "§ 71"):
    kept, with the number the readings that set the mark apart give, and the mark as "^"."""
    with_s = [k for k in votes if "§" in k]
    if sum(votes[k] for k in with_s) < 2:
        return None
    apart = Counter()
    for k in with_s:
        m = re.search(r"§ (\d{1,2}) (?:[?^*°'!1-9]|\\)(?= \n)", k)
        if m:
            apart[k] += votes[k]
    if apart:
        k = apart.most_common(1)[0][0]
        return re.sub(r"(§ \d{1,2}) \S+(?= \n)", r"\1 ^", k, count=1)
    plain = Counter({k: votes[k] for k in with_s if re.search(r"§ \d{1,2} \n", k)})
    return plain.most_common(1)[0][0] if plain else None


def by_columns(votes, bk, vis, pdf):
    """On a two-column page, where the other copy's columns are cut or ordered otherwise: the scan's own two readings,
    when they agree (both take the scan's blocks from its hOCR)."""
    if pdf in COLUMNS and vis == bk and votes[bk] >= 2:
        return bk
    return None


def by_speck(votes, bk, vis):
    """Each copy agrees with itself and not with the other, over a point or a comma: a speck on one copy's paper (the
    copies were printed alike), so the reading without it."""
    if len(votes) != 2 or vis != bk or votes[bk] != 2:
        return None
    (a, _), (b, _) = votes.most_common()
    ta, tb = a.split(" "), b.split(" ")
    short, long_ = (ta, tb) if len(ta) < len(tb) else (tb, ta)
    if len(long_) != len(short) + 1:
        return None
    for i in range(len(long_)):
        if long_[:i] + long_[i + 1:] == short:
            nxt = long_[i + 1] if i + 1 < len(long_) else ""
            if long_[i] == "." and (nxt == NL or nxt[:1].isupper()):
                return " ".join(long_)          # a sentence's end: printed, faint in the other copy
            return " ".join(short) if long_[i] in {".", ","} else None
    return None


OPEN_B, CLOSE_B = {"(", "{", "[", "\\"}, {")", "}", "]", "|", "J"}


def note_words(k):
    """A reading of a passage of the notes -> its words, the brackets made alike, the marks and line ends left out."""
    out = []
    toks = [t for t in k.split(" ") if t]
    for i, t in enumerate(toks):
        if t == NL:
            continue
        nxt = next((u for u in toks[i + 1:] if u != NL), "")
        if t in OPEN_B:
            out.append("[")
        elif t in CLOSE_B and (out and out[-1] in {".", ","} or nxt in OPEN_B or not nxt or nxt == NL):
            out.append("]")
        elif (MARK_TOKEN.fullmatch(t) or t in "*^®•\"'") and (nxt in OPEN_B or nxt == "[") :
            continue                                     # a note's figure, before its bracket
        elif re.fullmatch(r"[*^®•+%#&°'\"‘’“”]", t):
            continue
        else:
            out.append(t)
    return out


def by_notes(votes, bk, vis):
    """A passage of the translator's notes ("¹ [Verhältnisse.] ² [Reading, with Erdmann, ...]"), where each
    reading breaks the lines its own way, reads the note's figure as it likes, and spells the German its own way:
    the base's words in the base's lines, each word the one most readings have (else Vision's), each figure "^"."""
    if not any("[" in k for k in votes):
        return None
    words = {k: note_words(k) for k in votes}
    base = words[bk]
    same = [k for k in votes if len(words[k]) == len(base)]
    if sum(votes[k] for k in same) < 3:
        return None
    chosen = []
    for i, w in enumerate(base):
        c = Counter()
        for k in same:
            c[words[k][i]] += votes[k]
        top, n = c.most_common(1)[0]
        if n < 2 and vis in same:
            top = words[vis][i]
        chosen.append(top)
    if sum(1 for i, w in enumerate(base) if chosen[i] != w and not w.isalpha() and w not in "[],.;:") > 1:
        return None                                       # the readings differ in more than words: look
    # the base's tokens, its words replaced, its figures before a bracket made "^"
    out, j = [], 0
    toks = [t for t in bk.split(" ") if t]
    for i, t in enumerate(toks):
        nxt = next((u for u in toks[i + 1:] if u != NL), "")
        if t == NL:
            out.append(t)
        elif (MARK_TOKEN.fullmatch(t) or t in "*^®•\"'") and (nxt in OPEN_B or nxt == "[") or re.fullmatch(r"[*^®•+%#&°'\"‘’“”]", t):
            out.append("^" if nxt in OPEN_B or nxt == "[" else t)
        else:
            out.append(chosen[j] if j < len(chosen) else t)
            j += 1
    return " ".join(out)


def by_two(votes):
    """Two readings agree and the others each read it their own way: the two."""
    (top, n), *rest = votes.most_common()
    if n == 2 and rest and all(m == 1 for _, m in rest) and len(rest) >= 2:
        return top
    return None


def by_one_each(votes):
    """Where no reading has two votes (Volume V has only the scan's two readings; elsewhere the three can all
    differ): the reading with the fewest unknown words, then the fewest words of mixed case (small capitals misread:
    PorPHYRY), then the fewest stray quotation marks and specks, if one reading is best on that count. None if the
    readings differ in words that are all real (a true choice, left to the scan)."""
    if any(n >= 2 for n in votes.values()) or len(votes) < 2:
        return None
    def score(k):
        ts = [t for t in k.split(" ") if t and t != NL]
        unknown = sum(1 for t in ts if re.search(r"[A-Za-z]", t) and not real_word(t))
        mixed = sum(1 for t in ts if re.search(r"[a-z].*[A-Z]|[A-Z]{2,}.*[a-z]|^[a-z]+[A-Z]", t))
        marks = sum(1 for t in ts if not re.search(r"\w", t))
        return (unknown, mixed, marks)
    ranked = sorted(votes, key=score)
    best, rest = ranked[0], ranked[1:]
    if score(best) == score(rest[0]):
        return None
    words = lambda k: [t.lower() for t in k.split(" ") if re.search(r"[A-Za-z]", t)]
    # two readings of real, different words: the scan decides
    if all(score(k)[0] == 0 for k in votes) and len({tuple(words(k)) for k in votes}) > 1:
        return None
    return best


def page(pdf, report=None, part="body"):
    """Reconcile one page's text (part "body") or its marginal notes (part "margin"). Returns [(surface tokens of the
    line, base hOCR line (text, bbox, size) or None)]."""
    printed = printed_page(pdf)
    blines = [l for l in base_pages(part)[pdf]]
    strip = (lambda ls, p: strip_furniture(ls, p, pdf)) if part == "body" else (lambda ls, p: list(ls))
    btexts = strip([l[0] for l in blines], printed)
    # keep the base lines that survived furniture stripping, in order
    kept, i = [], 0
    for l in blines:
        if i < len(btexts) and l[0] == btexts[i]:
            kept.append(l)
            i += 1
    base = tokens(btexts)
    bkey = [key(t) for t in base]
    vlines = strip(vision_lines(pdf, part), printed)
    if part == "body" and blines and btexts and blines[0][0] != btexts[0] and pdf not in OPENERS:
        head = {w.upper() for w in re.findall(r"\w+", blines[0][0])} | {"PLOTINUS"}
        while vlines and len(vlines[0]) < 60 and "§" not in vlines[0] and set(w.upper() for w in re.findall(r"\w+", vlines[0])) <= head | {
                w for w in re.findall(r"\w+", vlines[0]) if re.fullmatch(r"[\dIlOoSgzЗбІ]{1,3}", w)}:
            vlines = vlines[1:]                  # the head Vision gave as two or three lines
    readings = [tokens(vlines)]
    bw = [w for l in base_pages()[pdf] for w in TOKEN.findall(l[0]) if len(w) > 3]
    for (_, leaves, off, vol), (_, mleaves, _, _) in zip(witnesses(), witnesses(part)):
        if vol != volume(pdf):
            continue
        leaf = leaf_for(leaves, off, printed, bw)          # found by the text, whichever part is read
        if leaf is not None:
            readings.append(tokens(strip(mleaves.get(leaf, []), printed)))
    readings = [r for r in readings if len(r) > (3 if part == "body" else 0)]
    rkeys = [[key(t) for t in r] for r in readings]
    ops = [difflib.SequenceMatcher(None, bkey, rk, autojunk=False).get_opcodes() for rk in rkeys]

    # every base range some reading disputes, merged when closer than two agreed tokens
    spans = sorted((a1, a2) for o in ops for op, a1, a2, _, _ in o if op != "equal")
    merged = []
    for a1, a2 in spans:
        if merged and a1 <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], a2)
        else:
            merged.append([a1, a2])

    out, pos = [], 0
    bline = [0] * len(base)                    # the base line each base token is on
    for i in range(1, len(base)):
        bline[i] = bline[i - 1] + (base[i - 1] == NL)
    src = []                                   # for each output token, the base line it comes from
    for a1, a2 in merged:
        w1, w2 = max(0, a1 - 1), min(len(base), a2 + 1)
        if w1 < pos:                                      # overlaps the window just decided
            w1 = pos
        cands = {" ".join(bkey[w1:w2]): base[w1:w2]}
        votes = Counter({" ".join(bkey[w1:w2]): 1})
        vis = from_vision = None
        for n, (o, r, rk) in enumerate(zip(ops, readings, rkeys)):
            got = read_window(o, rk, w1, w2)
            if got is None:
                continue
            k = " ".join(got)
            votes[k] += 1
            surf = read_window(o, r, w1, w2)
            if n == 0:                                    # Vision: spelling used only if no other reading has it
                vis = k
                cands.setdefault(k, surf)
                from_vision = k
            elif k not in cands or k == from_vision:
                cands[k] = surf
                if k == from_vision:
                    from_vision = None
        (top, n), *rest = votes.most_common()
        second = rest[0][1] if rest else 0
        bk = " ".join(bkey[w1:w2])
        settled_now = n >= 3 and n >= 2 * second
        shown = lambda k: k.replace(NL, "⏎") if k is not None else None
        done = SETTLED if part == "body" else SETTLED_NOTES
        decided = done.get((pdf, shown(bk)))
        if decided is None and vis is not None:
            decided = done.get((pdf, shown(vis)))
        if decided is not None:                           # settled on the scan, by eye
            top = decided.replace("⏎", NL)
            if top not in cands:
                cands[top] = [t for t in top.split(" ") if t]
        elif not settled_now:
            better = (by_lines(votes, bk) or by_accent(votes, vis) or by_figures(votes) or by_case(votes) or by_rule(votes)
                      or by_dash(votes) or by_leaders(votes, pdf) or by_pronoun(votes) or by_abbreviation(votes) or by_small_caps(votes) or by_lost_dash(votes) or by_dropped_words(votes, [" " + " ".join(t for t in rk if t != NL) + " " for rk in rkeys]) or by_columns(votes, bk, vis, pdf) or by_speck(votes, bk, vis) or by_section(votes) or by_notes(votes, bk, vis) or by_vocabulary(votes) or by_mark(votes) or by_two(votes) or by_quotes(votes, vis) or by_one_each(votes))
            if better is not None:
                top = better
            elif report is not None:
                report.append((pdf if part == "body" else f"{pdf}n", bk, vis, votes.most_common(4),
                               base[:w1].count(NL) + (1 if w1 < len(base) and base[w1] == NL else 0)))
        surf = cands.get(top)
        if surf is None:
            surf = [t for t in top.split(" ") if t]
        surf = [SPELLING.get(t, t) for t in surf]
        src += bline[pos:w1]
        start = bline[w1] if w1 < len(base) else (bline[-1] if base else 0)
        line_ = start
        last = bline[w2 - 1] + (base[w2 - 1] == NL) if w2 > w1 else start   # the base line the window ends on
        for t in surf:
            src.append(line_)
            if t == NL:          # each break moves to the next printed line, within the lines the window covers
                line_ = min(line_ + 1, last)
        out += base[pos:w1] + list(surf)
        pos = w2
    src += bline[pos:]
    out += base[pos:]
    out = curl([SPELLING.get(t, t) for t in out])

    lines, cur, curs, homes = [], [], [], []
    for t, l in zip(out, src):
        if t == NL:
            lines.append(cur)
            homes.append(Counter(curs).most_common(1)[0][0] if curs else l)
            cur, curs = [], []
        else:
            cur.append(t)
            curs.append(l)
    if cur:
        lines.append(cur)
        homes.append(Counter(curs).most_common(1)[0][0])
    return [(l, kept[h] if h < len(kept) else None) for l, h in zip(lines, homes)]


def curl(toks):
    """Make straight quotation marks (from Vision, or a reading settled by eye) curly: an apostrophe between a word
    and s/t/ll…, else opening or closing as the marks before it on the page leave a quotation open or not."""
    out, single, double = [], 0, 0
    for i, t in enumerate(toks):
        prev = out[-1] if out else NL
        nxt = toks[i + 1] if i + 1 < len(toks) else NL
        if t == "'":
            if prev[-1:].isalnum() and nxt in ("s", "t", "d", "ll", "re", "ve", "m"):
                t = "’"
            elif single > 0 and (prev[-1:].isalnum() or prev in ".,;:?!)-—" or nxt in (NL, ",", ".", ";", ":", "-", "—", ")")):
                t = "’"
            else:
                t = "‘"
        elif t == '"':
            t = "”" if double > 0 else "“"
        if t == "‘":
            single += 1
        elif t == "’" and not (prev[-1:].isalnum() and nxt[:1].isalpha() and nxt in ("s", "t", "d", "ll", "re", "ve", "m")):
            single = max(0, single - 1)
        elif t == "“":
            double += 1
        elif t == "”":
            double = max(0, double - 1)
        out.append(t)
    return out


def join(toks):
    """Surface tokens of a line -> text, spaced the way print spaces them."""
    s = ""
    for t in toks:
        if not s:
            s = t
        elif t in ",.;:?!)]’”" or t in "-—" or t[0] in "₀₁₂₃₄₅₆₇₈₉" or s[-1] in "([‘“—" or s.endswith("-") \
                or t == "'" and s[-1].isalnum() \
                or s[-1] in "'’" and len(s) > 1 and s[-2].isalnum() and t in ("s", "t", "d", "ll", "re", "ve", "m"):
            s += t
        else:
            s += " " + t
    return s


def main():
    report, chunks, geometry = [], [], ["pdf\tline\tx0\ty0\tx1\ty1\tsize"]
    notes, ngeometry = [], ["pdf\tline\tx0\ty0\tx1\ty1\tsize"]
    for pdf in PAGES:
        ls = page(pdf, report)
        chunks.append(f"<!-- Page {pdf} -->\n\n" + "\n".join(join(t) for t, _ in ls) + "\n\n---\n")
        for i, (_, home) in enumerate(ls):
            if home:
                geometry.append("\t".join(map(str, (pdf, i, *home[1], home[2]))))
        if VOTE_MARGINS and base_pages("margin").get(pdf):
            ms = page(pdf, report, "margin")
            notes.append(f"<!-- Page {pdf} -->\n\n" + "\n".join(join(t) for t, _ in ms) + "\n\n---\n")
            for i, (_, home) in enumerate(ms):
                if home:
                    ngeometry.append("\t".join(map(str, (pdf, i, *home[1], home[2]))))
    (ROOT / "proofreading" / "reconciled.md").write_text("\n".join(chunks), encoding="utf-8")
    # where each line of reconciled.md was printed: the box and type size (x_size) of the hOCR line it came from
    (ROOT / "proofreading" / "geometry.tsv").write_text("\n".join(geometry) + "\n", encoding="utf-8")
    # the marginal notes, voted the same way, and where each of their lines was printed
    (ROOT / "proofreading" / "margins-reconciled.md").write_text("\n".join(notes), encoding="utf-8")
    (ROOT / "proofreading" / "margin-geometry.tsv").write_text("\n".join(ngeometry) + "\n", encoding="utf-8")
    rows = ["# Passages the vote leaves open", "",
            "Each is decided on the scan and recorded in scripts/settled.py as (PDF page, base reading): chosen reading.", "",
            "| PDF:line | p. | base (Archive OCR of the scan) | Vision | votes |", "|---|---|---|---|---|"]
    for pdf, bk, vis, top, line in report:
        esc = lambda s: (s or "").replace("|", "\\|").replace("\n", "⏎")
        n = int(str(pdf).rstrip("n"))
        rows.append(f"| {pdf}:{line} | {printed_page(n)} | `{esc(bk)}` | `{esc(vis)}` | "
                    + ", ".join(f"`{esc(k)}` {n}" for k, n in top) + " |")
    (ROOT / "proofreading" / "open.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(PAGES)} pages; {len(report)} open passages on {len({r[0] for r in report})} pages "
          f"({sum(1 for r in report if str(r[0]).endswith('n'))} in the marginal notes)")


if __name__ == "__main__":
    main()
