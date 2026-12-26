# Critique of Pure Reason (1929): plan

## The book

Immanuel Kant's *Critique of Pure Reason*, translated by Norman Kemp Smith (Professor of Logic and Metaphysics in the
University of Edinburgh). London: Macmillan and Co., Limited, 1929; printed by R. & R. Clark, Edinburgh. About 680
pages: the Translator's Preface, a table of contents of the first edition and the full table of contents, the two
prefaces (A and B), the text of the second edition with the first edition's passages that the second replaced, and an
index. Kant's own pagination of both editions is printed in the margin (A 257, B 313), as everyone cites the
*Critique*.

The edition followed is the first impression of 1929. The second impression (1933) carries Kemp Smith's corrections,
which are not used: they may still be in copyright in the United States, and the later printings are not witnesses
for the 1929 text.

## Rights

United States: published in 1929, so in the public domain since 1 January 2025. Kemp Smith died in 1958: in life +
70 countries the translation is in copyright until the end of 2028. The edition is marked U.S. public domain only.

## Scans

- **Primary:** the Internet Archive's `dli.ministry.14469` (Digital Library of India, 600 ppi), a copy of the 1929
  first impression (title page dated 1929, verso "COPYRIGHT / PRINTED IN GREAT BRITAIN"). Its files carry the prefix
  `E00402_Immanuel%20Kants%20Critique%20of%20Pure%20Reason`.
- **Witness:** Osmania University's copy of the 1929 impression, `in.ernet.dli.2015.207294` (600 ppi); the same copy is
  also on the Archive as `immanuelkantscri032379mbp`, an earlier processing of the same pages, so it is not a further
  witness.
- Not used: `immanuelkantscri0000norm_m9p2` (1958 reprint), `bwb_S0-EDR-114` (1965 St. Martin's), `isbn_333057139`
  (a later Macmillan reprint), `immanuelkantscri0000norm` (1933, lending only): all of the corrected text.
- The edge check (tools/check_scan_edges.py) passed for both (0 of 1286 and 0 of 1270 page sides flagged, 25 Dec
  2026), and full pages of both were looked at (PDF 300-301): margins whole, the A/B numbers in the margin legible.

### The primary scan's leaves

PDF page p is leaf p - 1 (the PDF keeps leaf 0; scripts/volumes.py). Printed p. 1 is PDF 20; roman pages i-xiv are
PDF 6-19. Five spreads were scanned twice, and the second copy of each is left out: PDF 87-88 (pp. 66-67 again),
125-126 (pp. 102-103), 209-210 (pp. 184-185), 287-288 (pp. 260-261) and 413-414 (pp. 384-385). One leaf was not
scanned at all: pp. 391-392, between PDF 419 (p. 390) and 420 (p. 393); they are set from the Osmania copy. So the
printed page is PDF - 19 to PDF 86, - 21 to 124, - 23 to 208, - 25 to 286, - 27 to 412, - 29 to 419, and - 27 from
420 to the end (PDF 712, p. 685).

## Existing free editions

Project Gutenberg and Standard Ebooks have Meiklejohn's translation (1855), not Kemp Smith's, the one English
readers and scholars cite. Kemp Smith's is free only as scans with raw OCR.

## Work

1. Readings: read_scan.py (Archive hOCR + Vision of the primary), Vision of the witness from its PDF.
2. reconcile.py: settle every page by vote; the open passages checked on the scan.
3. Layout: the A/B marginal numbers kept, as links and labels; Kemp Smith's footnotes and his bracketed notes; the
   first edition's passages as printed; the two tables of contents; the index, linked.
4. Italics (slant), then EPUB, PDF, MOBI and release.
