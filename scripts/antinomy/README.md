# The Antinomy's two-column pages (PDF 424–448, pp. 397–421)

Run in order, from this folder, to rebuild the passage that proofreading/hand.md sets from p. 423, line 26:

1. `python3 antinomy.py`: each page's lines from the hOCR's word boxes, sorted into left column, right column,
   full-width headings and notes; each line's text voted among the readings (Vision by columns and by page, the
   reconciled text, and the other copy's two readings). Writes ant.json.
2. `python3 assemble.py`: each conflict and observation, the left column across its pages and then the right, with
   the A/B references from proofreading/margin-additions.txt. Writes ant-draft.md and ant-review.txt (lines the
   readings disagree on, and hyphens kept).
3. `python3 finalize.py`: the marks and notes, and the corrections, each read on the scan. Writes ant-final.md,
   which was copied into hand.md (and corrected there afterwards: hand.md is the text).
