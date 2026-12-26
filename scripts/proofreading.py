"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page,
and a correction must keep the page's count of lines: the lines' geometry, the headings (layout.STRUCTURE) and the
hand-set lines are found by their place on the page. A line to drop becomes empty; a signature or date set at the right
of a line stays on it (layout.split_signatures sets it on a line of its own).

These are words every reading got wrong the same way, so the vote could not see them, and the book's obvious
misprints (listed in proofreading/book-errors.md and in the note on the text).
"""

PROOFREADING = [
    # the book's misprints
    # words every reading got wrong
]


CORRECTIONS_1927 = []      # (the Enneads' name for a later printing's corrections: none here)


# Dates in italic the readings garbled (9th as "2th" or "gtA", 10th as "loth"), each read on the scan: on its page,
# every occurrence of the old text becomes the new
DATES_ON_PAGE = []
