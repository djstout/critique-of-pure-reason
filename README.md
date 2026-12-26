<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Anamnesis Edition: Immanuel Kant, Critique of Pure Reason, translated by Norman Kemp Smith" width="260">
</p>

<h1 align="center">Critique of Pure Reason</h1>

<p align="center">
  <em>by Immanuel Kant · translated by Norman Kemp Smith · London: Macmillan and Co., 1929</em><br>
  An Anamnesis Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/critique-of-pure-reason/releases/latest/download/Critique.of.Pure.Reason.epub"><b>Anamnesis Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/critique-of-pure-reason/releases/latest/download/Critique.of.Pure.Reason.pdf"><b>Anamnesis Edition PDF</b></a> ·
  <a href="https://github.com/djstout/critique-of-pure-reason/releases/latest/download/Critique.of.Pure.Reason.mobi"><b>Kindle MOBI</b></a><br>
  <a href="https://archive.org/details/dli.ministry.14469">Original book (scan)</a> ·
  <a href="https://github.com/djstout/critique-of-pure-reason/releases">All releases</a>
</p>

---

The *Critique of Pure Reason* (1781, revised 1787) asks what we can know without experience, and answers that the
mind brings space, time and the categories to everything it knows, so that knowledge reaches as far as possible
experience and no further. It is the founding work of modern philosophy after Hume. Norman Kemp Smith's translation
is the one English readers and scholars cite. This Anamnesis Edition rebuilds its first impression of 1929 from scans,
so you can read it comfortably on a phone or e-reader, or print it.

## Downloads

### The Anamnesis Edition

| File | Description |
|---|---|
| [**EPUB**](https://github.com/djstout/critique-of-pure-reason/releases/latest/download/Critique.of.Pure.Reason.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best. |
| [**PDF**](https://github.com/djstout/critique-of-pure-reason/releases/latest/download/Critique.of.Pure.Reason.pdf) | For a computer, or for printing: 756 pages at 6 × 9 inches, with every link working. |
| [**MOBI**](https://github.com/djstout/critique-of-pure-reason/releases/latest/download/Critique.of.Pure.Reason.mobi) | For a Kindle: its web browser downloads this file straight to the Kindle (a Kindle's browser will not download an EPUB). It reads like the EPUB. |

### The original book

| File | Description |
|---|---|
| [**Scan (PDF)**](https://archive.org/details/dli.ministry.14469) | The 1929 first impression, as scanned by the Digital Library of India ([Internet Archive](https://archive.org/details/dli.ministry.14469)). |
| [**Second copy**](https://archive.org/details/in.ernet.dli.2015.207294) | Osmania University's copy of the same impression, read beside it. |

Use them to check anything in this edition.

## Why this edition

Project Gutenberg and Standard Ebooks have J. M. D. Meiklejohn's translation of 1855, not Kemp Smith's. Kemp Smith's
translation is free only as scans with their raw OCR, which run the margin's A and B page numbers into the text, lose
the italics and the notes, and turn the index's two columns into one garbled list.

## What the edition adds

- **Kant's pagination of both editions** (A 7, B 11), which the book prints in the margin and by which the *Critique*
  is cited, kept at its place in the text as small labels.
- **Both editions' text as Kemp Smith gives it:** the second edition, with the first edition's passages it replaced
  or left out, in the text and in the notes, the two prefaces and the first edition's table of contents.
- **All 859 notes**, Kemp Smith's and Kant's, each tied to its mark and giving its page.
- **The book's headings in the Contents**, from the Doctrine of Elements down to its sections and numbered
  paragraphs (§ 1 to § 27), so you can find your place by them.
- **The tables of judgments and categories** set as tables, and the Antinomy's thesis and antithesis, printed on facing
  pages, set one after the other.
- **The index**, read column by column and proofread on the scan, with every page number a link.
- **The italics.** None of the readings keeps them. They were recovered by measuring the slant of every word on the
  scan and checked by eye.
- **The printed page numbers**, so "go to page" in your reader uses the 1929 pages.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

## How accurate is it?

No paid OCR was used. Each page was read several ways: the Internet Archive's OCR and Apple Vision of the primary
scan, and Apple Vision of the Osmania copy. Where they differ, the reading most of them share was taken, and every
place that did not settle it was checked on the scan.

- The corrections live in [`scripts/proofreading.py`](scripts/proofreading.py),
  [`proofreading/word-fixes.tsv`](proofreading/word-fixes.tsv) and the places decided by eye in
  [`scripts/settled.py`](scripts/settled.py), each checked against the scan. The book's few obvious misprints are
  listed in [`proofreading/book-errors.md`](proofreading/book-errors.md) with the words as printed.
- The primary scan lacks the leaf of pages 392–393; those pages are set from the Osmania copy.
- The corrections Kemp Smith made for the second impression (1933) are not in this edition, which follows the 1929
  text.

A misreading that all the readings share can still slip through. Before you quote the book, check the scan: every
page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/critique-of-pure-reason/issues) with the page number, what the edition
says, and what the scan says. Corrections confirmed against the scan go into the next release.

## Building it yourself

Everything is built from the readings of the scans in `proofreading/readings/` and `original/`, which are never
edited. All corrections live in the scripts and the lists in `proofreading/`, so every change to the text can be
traced.

You'll need Python 3 and Pillow. The PDF needs [WeasyPrint](https://weasyprint.org), and checking needs
[EPUBCheck](https://www.w3.org/publishing/epubcheck/). Remaking the readings of the scans needs macOS (for Apple
Vision) and the scans' page images (see `scripts/read_scan.py`).

```sh
python3 scripts/reconcile.py     # the readings compared and settled
python3 scripts/layout.py        # the text laid out from the settled readings and the line geometry
python3 scripts/notes.py         # the notes, tied to their marks
python3 scripts/find_italics.py  # the italics, from the slant of each word, and the quotation marks
python3 scripts/build_epub.py    # the EPUB, in a few seconds
python3 scripts/check_epub.py    # XML errors, broken links and leftovers
python3 scripts/build_pdf.py     # the PDF (brew install weasyprint)
epubcheck "build/Critique of Pure Reason.epub"   # the official validator (brew install epubcheck)
```

### What's where

```
original/        the scan, its OCR (the Internet Archive's hOCR) and page numbers; the Osmania copy in witnesses/
artwork/         the cover
scripts/
  read_scan.py         the Apple Vision reading of every page
  reconcile.py         the readings compared and settled, word by word (settled.py: the places decided by eye)
  margins.py           Kant's A and B page numbers, read from the margin
  proofreading.py      every correction, checked against the scan
  text.py              the settled text with those corrections, which the other scripts read
  layout.py            paragraphs, headings and tables, from the position of each line
  notes.py             ties each note to its mark
  read_slant.py        measures how much every word on the scan leans
  find_italics.py      turns that into the italics; also sets the quotation marks
  index_draft.py       the index's columns from the OCR's word boxes (proofreading/index.md is the proofread index)
  build_epub.py        turns all that into the EPUB
  build_pdf.py         typesets the EPUB as a PDF
  check_epub.py        checks a build and counts known problems
  make_release.py      builds, checks and publishes a GitHub release
proofreading/    the readings, the settled text, the passages set by hand, the notes' marks, the italics, the index,
                 the book's own mistakes, and the note on the text
docs/            the plan
build/           the EPUB (the PDF is attached to releases instead)
```

## Copyright and sources

**This edition is in the public domain in the United States**, where works published in 1929 entered it on
1 January 2025. Norman Kemp Smith died in 1958, so in countries where copyright lasts seventy years from the
translator's death the translation is in copyright until the end of 2028: download it there only if your country's
law allows.

The scan is the Digital Library of India's, on the Internet Archive:
[dli.ministry.14469](https://archive.org/details/dli.ministry.14469). The second copy read beside it is Osmania
University's, [in.ernet.dli.2015.207294](https://archive.org/details/in.ernet.dli.2015.207294).
