"""Tie each note to its mark in the text, and number the notes through the book.

The book has three kinds of note at the foot of a page: Kant's, lettered (a, b, …); the translator's, numbered (1, 2, …),
mostly a German word or a reading, in brackets; and, marked with an asterisk, a passage of the first edition (A) that
the second (B) left out or rewrote, set in the text's own type. The readings garble the small superior letters and
figures past use (into ’, *, ®, ?, !, a stray figure, or nothing), so the marks are found on the scan instead:
proofreading/marks.tsv (scripts/find_marks.py) has each raised glyph, the hOCR word it follows and that word's line.
Each is placed in the text by aligning the page's hOCR words with its words in proofreading/text.md; the garbled
mark the readings left there is taken off.

On each page the marks, in the order they stand, are paired with the page's notes. Kant's and the translator's marks
are interleaved in the text while their notes are set in two runs (Kant's first): where the page has both, the kind of
each mark is read on the scan and given in MARKS (below). The passages set by hand (proofreading/hand.md) give their
marks as {^a}, {^1}, and their notes as "[a] text": these pair in order.

Writes proofreading/text-notes.md: the text with each mark as [^n] and each note as "[^n]: text" (n through the book).
Reports pages whose marks and notes do not pair in proofreading/notes-check.md.
"""
import csv
import difflib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text.md"
OUT = ROOT / "proofreading" / "text-notes.md"
REPORT = ROOT / "proofreading" / "notes-check.md"
MARKS_FOUND = ROOT / "proofreading" / "marks.tsv"

A_TEXT = re.compile(r"\[(?:In [AB]\b|In the first edition|This heading|The next|The following|"
                    r"This (?:paragraph|passage|sentence)|[^\]]*(?:substituted in B|omitted in B|in place of))")
# Marks read on the scan where the search misses some or finds too many, or the page has notes of both kinds: PDF
# page -> the word each mark follows, in order on the page (proofreading/note-marks.tsv: the page, a tab, the
# words with a space between), as the text has it but for its stops and marks ("faith";
# "To#2" its second time on the page; "all>limits" the one before "limits", "the<all" the one after "the"; a word as
# read where the reading garbled it; "~all" in a note's text; "=*" the mark itself, as read; "!(§_3_*)→(§_3⟨⟩)" the
# text as it stands and as it is to be, "_" for a space and ⟨⟩ for the mark; "&Saturn" a second mark of the note of
# the mark before), with
# its kind where the page has both ("a:faith" Kant's, "1:faith" the translator's, "*:faith" a first-edition passage);
# or "n2:faith" the page's second note; or, where the marks found are right but the page has both kinds, only their
# kinds in order ("@11*a"), or "@" for the marks found, in order.
MARKS = {int(r.split("\t")[0]): r.split("\t")[1].split()
         for r in (ROOT / "proofreading" / "note-marks.tsv").read_text(encoding="utf-8").splitlines()
         if r and not r.startswith("#")}
# Raised glyphs that are no mark (a superior figure of a formula, a degree sign): (PDF page, the hOCR word)
NOT_MARKS = set()


def blocks(text):
    """[(page key, [lines])]: the text page by page ("<!-- Page 70 -->", "<!-- Page p392 -->")."""
    out = [("", [])]
    for l in text.split("\n"):
        m = re.fullmatch(r"<!-- Page (p?\d+) -->", l.strip())
        if m:
            out.append((m.group(1), [l]))
        else:
            out[-1][1].append(l)
    return out


NOTE_LINE = re.compile(r"\[(\S{1,3})\] ")


def split_side_by_side(lines):
    """A line of the translator's short notes set side by side ("[^] [Glaube.] ^ [Unglaube.]") -> one line each."""
    out = []
    for l in lines:
        m = re.match(r"\[(\S{1,3})\] (.*)", l)
        if not m or not m.group(2).startswith("["):
            out.append(l)
            continue
        parts = re.split(r"(?<=\])\s+(\S{0,2})\s?(?=\[|\((?=[^)]*\]$))", m.group(2))
        out.append(f"[{m.group(1)}] {parts[0]}")
        for k in range(1, len(parts), 2):
            # (a bracket read as a parenthesis: "(“§ 6” added in B.]")
            out.append(f"[{parts[k] or '?'}] " + re.sub(r"^\((?=[^)]*\]$)", "[", parts[k + 1]))
    return out


def kind_of(body):
    b = re.sub(r"^\S{0,2}\s?(?=\[)", "", body)
    if A_TEXT.match(b) and not re.fullmatch(r"\[[^\]]*\]", b.strip()):
        return "*"
    if b.startswith(("[", "(")) and not b.startswith("[Note added"):
        return "1"
    return "a"


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def found_marks():
    """{PDF page: [(line top, x, hOCR word index, hOCR word, hOCR line's words)]}: the raised glyphs of marks.tsv
    that are marks: wide enough (not a quotation mark), high, at a word's end, and not a note's own label."""
    out = {}
    if not MARKS_FOUND.exists():
        return out
    rows = [r for r in csv.reader(MARKS_FOUND.open(encoding="utf-8"), delimiter="\t") if r and not r[0].startswith("#")]
    seen = {}
    for p, top, x0, x1, bot, tp, k, w, wx1, line in rows:
        p, top, x0, x1, k, wx1 = int(p), int(top), int(x0), int(x1), int(k), int(wx1)
        bot, tp = float(bot), float(tp)
        words = line.split(" ")
        if not (x1 - x0 >= 18 and bot <= 0.68 and 0.85 <= tp <= 1.2) or (p, w) in NOT_MARKS:
            continue
        if re.fullmatch(r"[\[(]?\d{3}[\])]?|[A-Z]{2,}\W*", w):
            continue                       # a page number or reference; a word in capitals
        if k == 0 and len(w) <= 2:
            continue                       # a note's label, at its line's start
        nxt = words[k + 1] if 0 <= k + 1 < len(words) else ""
        if nxt.startswith(("[", "(")) and len(w) <= 2:
            continue                       # a note's label, before its text (notes set side by side)
        if x1 < wx1 - 8 and x0 < wx1 - 5 and not re.search(r"[a-z][*®•^’”!?]", w):
            continue                       # within the word, not at its end (an ascender, a capital)
        seen[(p, top, k)] = (top, x0, k, w, words)  # (one mark to a word: the last glyph)
    for (p, _, _), m in seen.items():
        out.setdefault(p, []).append(m)
    return out


SYMBOL = r"[*°®•^’”!?]"


def text_candidates(toks):
    """The words the readings left a garbled mark on: a mark sign after a word, or a lone sign or figure."""
    out = []
    for t, (i, a, b, w) in enumerate(toks):
        if re.fullmatch(r"[*°®•^]{1,2}|[1-9]", w) and t:
            out.append(t - 1)
        elif re.search(rf"[\w.,;:)]{SYMBOL}{{1,2}}$", w) and not re.search(r"[‘“]", w) and \
                not (w.endswith(("?", "!")) and t + 1 < len(toks) and re.match(r"[A-Z‘“]", toks[t + 1][3])):
            out.append(t)
        elif re.search(r"[a-z][1-9]$", w):
            out.append(t)
    return out


def strip_mark(tok, next_tok):
    """A word with the garbled mark the readings left after it -> the word as printed."""
    m = re.match(r"(.*?[\w)\]’”])([^\w\]]*)$", tok)
    if not m:
        return tok
    core, tail = m.groups()
    # a closing quote ending the word that is the mark (judgments’): the word has no opening one
    if core[-1] in "’”" and not re.search(r"[‘“]", core):
        core, tail = core[:-1], core[-1] + tail
    core = re.sub(r"(?<=[a-z])[0-9]$", "", core)        # a figure read onto the word
    keep = ""
    for c in tail:
        if c in ".,;:—)":
            keep += c
        elif c in "?!" and keep[-1:] not in (".", ",", ";", ":") and not re.match(r"[\[(]?[a-z]", next_tok):
            keep += c
        elif c in "’”" and keep and keep[-1] in ".,;:?!":
            keep += c                               # a quotation closed after a stop: kept
    return core + keep


def place(lines, marks):
    """Where each found mark goes: (the page's words [(line index, start, end, word)], [word index or None])."""
    toks = []
    for i, l in enumerate(lines):
        if not l or l.startswith("<!--"):
            continue
        for m in re.finditer(r"⟦[^⟧]*⟧|\{page \d+\}|\{\w+\}|[^\s⟦]+", l):
            if not re.match(r"⟦|\{|\[\^", m.group(0)) and not (m.start() == 0 and NOTE_LINE.match(l)):
                toks.append((i, m.start(), m.end(), m.group(0)))
    tn = [norm(t[3]) for t in toks]
    by_line = {}
    for top, x, k, w, words in marks:
        by_line.setdefault(top, (words, []))[1].append(k)
    hw, at = [], []
    for top in sorted(by_line):
        words, ks = by_line[top]
        at += [len(hw) + k for k in sorted(ks)]
        hw += words
    sm = difflib.SequenceMatcher(None, [norm(w) for w in hw], tn, autojunk=False)
    pairs = {a + n: b + n for a, b, size in sm.get_matching_blocks() for n in range(size)}
    placed = []
    for h in at:
        t = pairs.get(h)
        if t is None:                       # the word itself unmatched (garbled): from its neighbours
            before = [pairs[x] + (h - x) for x in range(h - 1, h - 4, -1) if x in pairs]
            after = [pairs[x] - (x - h) for x in range(h + 1, h + 4) if x in pairs]
            t = (before or after or [None])[0]
        if t is None or not 0 <= t < len(toks):
            placed.append(None)
            continue
        if re.fullmatch(r"[\W\d]{1,3}", toks[t][3]) and t:     # the mark read as a word of its own
            t -= 1
        placed.append(t)
    return toks, placed


def heading_marks(toks, body):
    """The word "^" in a heading: the mark layout.py set there."""
    return [t for t, (i, a, b, w) in enumerate(toks) if w == "^" and body[i].startswith(("#", "{minor}", "{center}"))]


def set_mark(body, toks, t, n, lone=False):
    i, a, b, w = toks[t]
    if lone:                                    # the mark itself, as the readings give it
        head = body[i][:a].rstrip(" ")
        if not head or head.endswith(("⟧", "+")):          # at a paragraph's start: before its word
            body[i] = body[i][:a] + f"[^{n}]" + body[i][b:].lstrip(" ")
        else:                                              # after the word before it
            body[i] = head + f"[^{n}]" + body[i][b:]
        return
    if w == "^" and body[i].startswith(("#", "{minor}", "{center}")):
        body[i] = body[i][:a].rstrip(" ") + f"[^{n}]" + body[i][b:]
        return
    nxt = toks[t + 1][3] if t + 1 < len(toks) else ""
    end = b
    if t + 1 < len(toks) and toks[t + 1][0] == i and LONE_MARK.fullmatch(nxt):
        end = toks[t + 1][2]                    # the mark the readings set off as a word of its own: taken off
        nxt = toks[t + 2][3] if t + 2 < len(toks) else ""
    rest = body[i][end:]
    # the mark read as an opening quote on the next word, which no closing quote follows
    m = re.match(r" ([‘“])(?=\w)", rest)
    if m and not re.search(r"\w" + {"‘": "’(?!\\w)", "“": "”"}[m.group(1)], rest[:120]):
        rest = " " + rest[2:]
    body[i] = body[i][:a] + strip_mark(w, nxt) + f"[^{n}]" + rest


LONE_MARK = re.compile(r"[*°®•^“”’‘!?ªº&\\]{1,2}|[1-9]")


def renumber(out):
    """The notes numbered in the order of their marks in the text, and each page's notes set in that order."""
    order = {}
    for l in out:                         # (a note with no mark: where it stands; a mark in a note: after it)
        for n in re.findall(r"\[\^(\d+)\]", l):
            order.setdefault(n, len(order) + 1)
    new = [re.sub(r"\[\^(\d+)\]", lambda m: f"[^{order[m.group(1)]}]", l) for l in out]
    # each run of note lines in the order of their numbers
    j = 0
    while j < len(new):
        if re.match(r"\[\^\d+\]: ", new[j]):
            k = j
            while k < len(new) and re.match(r"\[\^\d+\]: ", new[k]):
                k += 1
            new[j:k] = sorted(new[j:k], key=lambda l: int(re.match(r"\[\^(\d+)\]", l).group(1)))
            j = k
        else:
            j += 1
    return new


# A closing quote the readings took for the mark, or a mark read as an opening quote
# on the next word: (pattern, replacement) on the finished text, each matching once.
M = r"(\[\^\d+\])"
QUOTE_FIX = [
    (r"‘natural" + M, r"‘natural’\1"),
    (r"‘body" + M, r"‘body’\1"),
    (r"‘extension" + M, r"‘extension’\1"),
    (r"‘right," + M, r"‘right’,\1"),
    (r"‘concept" + M, r"‘concept’\1"),
    (r"‘I" + M + r" \(pure", r"‘I’\1 (pure"),
    (r"prescribing ‘that" + M, r"prescribing\1 that"),
    (r"only ‘accidental," + M, r"only\1 accidental,"),
    (r"terms of the" + M + r" ‘mere", r"terms of the\1 mere"),
    (r"employment" + M + r" ‘\(in recognition", r"employment\1 (in recognition"),
    (r"original" + M + r" ‘apperception", r"original\1 apperception"),
    (r"schema," + M + r" ‘\[in so far", r"schema,\1 [in so far"),
    (r"sensation" + M + r" ‘\(sensatio", r"sensation\1 (sensatio"),
    (r"design" + M + r" ‘—an order", r"design\1—an order"),
    (r"happening" + M + r" “\)", r"happening\1)"),
    (r"which appear" + M + r" “\)", r"which appear\1)"),
    (r"thinks" + M + r" ‘can be distinct from the’ I ‘that intuits", r"thinks\1 can be distinct from the ‘I’ that intuits"),
    (r"space" + M + r" ‘\(geometry", r"space\1 (geometry"),
    (r"Reflection" + M + r" “\(reflexio", r"Reflection\1 (reflexio"),
    # misreadings of words broken at a line end, which word-fixes.tsv cannot reach before the lines are joined
    (r"\badvence\b", "advance"), (r"\bcompletelyadequate\b", "completely adequate"),
    (r"\bprincipleto\b", "principle to"), (r"intużtion", "intuition"), (r"Reason’ Owing", "Reason.’ Owing"),
]


def main():
    text = TEXT.read_text(encoding="utf-8")
    found = found_marks()
    out, report, seq = [], [], 0
    last_note = None            # index in out of the last note, which "[+]" carries on: Kant's or the first edition's
    last_any = None             # (a translator's note seldom runs on to the next page)
    for key, lines in blocks(text):
        # a note whose mark the readings lost, at the head of the notes ("[Formen.]"): not one carried on
        lines = split_side_by_side(["[?] " + l[4:] if l.startswith("[+] [") else l for l in lines])
        notes = [(i, NOTE_LINE.match(l).group(1), l[NOTE_LINE.match(l).end():])
                 for i, l in enumerate(lines) if NOTE_LINE.match(l) and not l.startswith("[+] ")]
        nums = list(range(seq + 1, seq + 1 + len(notes)))
        seq += len(notes)
        page = int(key) if key.isdigit() else None
        body = lines[:]           # (the notes' lines too: a note of the first edition's text has marks of its own)
        explicit = sum(len(re.findall(r"\{\^\w\}", l)) for l in body if l)
        if explicit or (notes and page is None):
            k = 0

            def sub(m):
                nonlocal k
                k += 1
                return f"[^{nums[k - 1]}]" if k <= len(nums) else m.group(0)
            body = [re.sub(r"\{\^\w\}", sub, l) if l else l for l in body]
            if k != len(nums):
                report.append(f"| {key} | {k} marks set by hand, {len(nums)} notes |")
        elif notes:
            kinds = [kind_of(b) for _, _, b in notes]
            if page in MARKS and not MARKS[page][0].startswith("@"):     # ("@" alone: the marks found, in order)
                toks, _ = place(body, [])
                spots, want, lone, literal = [], [], set(), {}
                for entry in MARKS[page]:
                    m_ = re.match(r"([a1*]|n\d+):", entry)        # its kind, or "n3:" the page's third note
                    kd, word = (m_.group(1), entry[m_.end():]) if m_ else ("", entry)
                    if word.startswith("&"):             # a second mark for the note of the mark before
                        kd, word = "&", word[1:]
                    if word.startswith("!"):             # the text itself, "_" for a space, "⟨⟩" where the mark goes
                        old, _, new = word[1:].replace("_", " ").partition("→")
                        new = new or old
                        old = old.replace("⟨⟩", "")
                        at = [(i, l.find(old)) for i, l in enumerate(body) if l and l.count(old) == 1]
                        if len(at) != 1:
                            report.append(f"| {page} | MARKS: {entry!r} is on the page {len(at)} times |")
                            continue
                        i, a = at[0]
                        t = max(t for t, x in enumerate(toks) if x[0] == i and x[1] < a + len(old))
                        spots.append(t)
                        want.append(kd)
                        literal[t] = (old, new)
                        continue
                    in_note = word.startswith("~")         # a mark in a note's text
                    word, sep, nth = word.lstrip("~").partition("#")
                    prev, _, word = word.rpartition("<")
                    word, _, nxt = word.partition(">")
                    bare = lambda x: re.sub(r"[^\w]", "", x)
                    lone_mark = word.startswith("=")
                    pool = [t for t, x in enumerate(toks) if bool(NOTE_LINE.match(body[x[0]])) == in_note]
                    words = [t for t in pool if bare(toks[t][3]) and not LONE_MARK.fullmatch(toks[t][3])]
                    # the mark as read: among every word; a word: among the words, the marks as read left out
                    seq_ = pool if lone_mark else words
                    hits = [t for t in pool if toks[t][3] == "^"] if word == "^" and in_note else \
                        heading_marks(toks, body) if word == "^" else \
                        [t for j, t in enumerate(seq_)
                         if (toks[t][3] == word[1:] if lone_mark else bare(toks[t][3]) == bare(word))
                         and (not nxt or j + 1 < len(seq_) and bare(toks[seq_[j + 1]][3]).startswith(bare(nxt)))
                         and (not prev or j and bare(toks[seq_[j - 1]][3]).endswith(bare(prev)))]
                    nth = int(nth) if nth else 1
                    if len(hits) < nth or (len(hits) > 1 and not sep and word != "^"):
                        report.append(f"| {page} | MARKS: {entry!r} is on the page {len(hits)} times |")
                        continue
                    spots.append(hits[nth - 1])
                    if lone_mark or word == "^" and in_note:
                        lone.add(hits[nth - 1])
                    want.append(kd)
                for h in heading_marks(toks, body):          # a heading's mark, where MARKS does not name it
                    if h not in spots:
                        at = sum(1 for x in spots if x < h)
                        spots.insert(at, h)
                        want.insert(at, "")
                if len([w for w in want if w != "&"]) != len(nums):
                    report.append(f"| {page} | MARKS gives {len(spots)} marks for {len(nums)} notes ({''.join(kinds)}) |")
                else:
                    first = [w for w in want if w != "&"]
                    order = list(range(len(nums)))
                    if first and all(w.startswith("n") for w in first):
                        order = [int(w[1:]) - 1 for w in first]
                        if sorted(order) != list(range(len(nums))):
                            report.append(f"| {page} | MARKS: notes {' '.join(first)} are not the page's {len(nums)} |")
                            order = None
                    elif any(first):
                        queues = {kd: [n for n in range(len(nums)) if kinds[n] == kd] for kd in set(kinds)}
                        try:
                            order = [queues[kd].pop(0) for kd in first]
                        except (KeyError, IndexError):
                            report.append(f"| {page} | MARKS: kinds {''.join(want)} do not fit the notes {''.join(kinds)} |")
                            order = None
                    if order is not None:
                        it = iter(order)
                        order = []
                        for w in want:
                            order.append(order[-1] if w == "&" else next(it))
                        for t, n_idx in sorted(zip(spots, order), reverse=True):
                            if t in literal:
                                i = toks[t][0]
                                body[i] = body[i].replace(literal[t][0], literal[t][1].replace("⟨⟩", f"[^{nums[n_idx]}]"))
                            else:
                                set_mark(body, toks, t, nums[n_idx], lone=t in lone)
            else:
                ms = sorted(found.get(page, []), key=lambda m: (m[0], m[1]))
                toks, placed = place(body, ms)
                ok = sorted(set(t for t in placed if t is not None))
                heads = heading_marks(toks, body)
                in_head = {t for t, x in enumerate(toks) if body[x[0]].startswith(("#", "{minor}", "{center}"))}   # (their marks are given)
                ok = sorted((set(ok) - in_head) | set(heads))
                if len(ok) != len(nums):
                    alt = sorted(set(text_candidates(toks)) - in_head | set(heads))
                    if len(alt) == len(nums):
                        ok = alt
                    else:
                        both = sorted(set(ok) & set(alt))
                        if len(both) == len(nums):
                            ok = both
                order = list(range(len(nums)))
                if MARKS.get(page) == ["@"]:
                    order = list(range(len(nums)))
                elif page in MARKS:                   # "@11a": the kinds of the marks found, in order
                    try:
                        queues = {kd: [n for n in range(len(nums)) if kinds[n] == kd] for kd in set(kinds)}
                        order = [queues[kd].pop(0) for kd in MARKS[page][0][1:]]
                    except (KeyError, IndexError):
                        report.append(f"| {page} | MARKS: kinds {MARKS[page][0]} do not fit the notes {''.join(kinds)} |")
                        order = None
                elif len(set(kinds)) > 1:
                    order = None
                shown = "; ".join(repr(toks[t][3]) for t in ok)
                if order is None:
                    report.append(f"| {page} | notes {''.join(kinds)} (both kinds); {len(ok)} marks: {shown} |")
                elif len(ok) != len(nums) or len(set(ok)) != len(ok) or ok != sorted(ok):
                    report.append(f"| {page} | notes {''.join(kinds)}; {len(ok)} marks: {shown} |")
                else:
                    for t, n_idx in sorted(zip(ok, order), reverse=True):
                        set_mark(body, toks, t, nums[n_idx])
        for (i, mark, _), n in zip(notes, nums):
            nb = body[i][NOTE_LINE.match(body[i]).end():]
            nb = re.sub(r"^[*°®•^“”’‘\"'!?]\s?(?=\[)", "", nb)
            body[i] = f"[^{n}]: {nb}"
        for l in body:
            if l.startswith("[+] "):             # a note carried on from the page before: joined to it
                if last_note is None:
                    last_note = last_any
                if last_note is None:
                    report.append(f"| {key} | a note carried on with no note before it |")
                else:
                    b = l[4:]
                    out[last_note] = (out[last_note][:-1] + b) if out[last_note].endswith("-") else out[last_note] + " " + b
            else:
                out.append(l)
                if l.startswith("[^") and "]: " in l[:8]:
                    last_any = len(out) - 1
                    if kind_of(l[l.index("]: ") + 3:]) != "1":
                        last_note = len(out) - 1
    out = renumber(out)
    text = "\n".join(out)
    for old, new in QUOTE_FIX:     # quotes next to a mark, settled on the scan
        text, n = re.subn(old, new, text)
        if n != 1:
            report.append(f"| – | QUOTE_FIX {old!r} matched {n} times |")
    OUT.write_text(text, encoding="utf-8")
    REPORT.write_text("# Notes to check on the scan\n\n| PDF | problem |\n|---|---|\n" + "\n".join(report) + "\n",
                      encoding="utf-8")
    print(f"{seq} notes; {len(report)} pages to check in {REPORT.name}")


if __name__ == "__main__":
    main()
