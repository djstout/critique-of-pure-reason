"""Rebuild the Antinomy's two-column pages (PDF 424-448) from the hOCR's line boxes, each line's text voted among the
readings; writes ant.json: {pdf: {"L": [(y, text, flag)], "R": [...], "F": [...]}}"""
import difflib, json, re, sys, unicodedata
from pathlib import Path
K = Path("/Users/daniel/Projects/Anamnesis Editions/Kant - Critique of Pure Reason (1929)")
sys.path.insert(0, str(K / "scripts")); sys.path.insert(0, str(Path(__file__).parent))
from hw import lines as hlines
R = K / "proofreading" / "readings"
rec = {int(n): x for n, x in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)\n\n---\n", (K / "proofreading/reconciled.md").read_text(), re.S)}

def norm(t):
    t = unicodedata.normalize("NFC", t).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", t).strip()

def pool(pdf):
    out = {}
    def txt(f):
        if not f.exists(): return []
        ls = f.read_text(encoding="utf-8").splitlines()
        if f.suffix == ".tsv": ls = [l.split("\t", 1)[-1] for l in ls]
        return [l for l in ls if l.strip() and not l.strip().startswith("{")]
    out["vc"] = txt(R / "vision-columns" / f"{pdf:04d}.txt")
    out["vf"] = txt(R / "vision" / f"{pdf:04d}.txt")
    out["rc"] = [l for l in rec[pdf].split("\n") if l.strip() and not l.startswith("{")]
    w = pdf - 7
    out["wc"] = txt(R / "vision-columns-in.ernet.dli.2015.207294" / f"{w:04d}.txt")
    out["wf"] = txt(R / "vision-in.ernet.dli.2015.207294" / f"{w:04d}.tsv")
    return out

def best(t, cands):
    nt = norm(t); bs, br = None, 0
    for c in cands:
        nc = norm(c)
        sm = difflib.SequenceMatcher(None, nt, nc, autojunk=False)
        if sm.real_quick_ratio() < 0.6 or sm.quick_ratio() < 0.6: continue
        r = sm.ratio()
        if r > br: bs, br = c, r
    return bs if br >= 0.8 else None

REFS = re.compile(r"^(?:[{(]?\s*)?(?:[AB8]\s?\d{3}\s*)+[})]?\s*|\s*[{(]?\s*(?:[AB8]\s?\d{3}\s*)+[})]?$")
res = {}
for pdf in range(424, 449):
    W, H, ls = hlines(pdf)
    P = pool(pdf)
    spans = [(ws[0][0][0], ws[-1][0][2]) for ws in ls]
    g = min(range(int(0.42 * W), int(0.58 * W), 5), key=lambda x: sum(a < x < b for a, b in spans))
    page = {"L": [], "R": [], "F": [], "W": W, "H": H, "g": g}
    split = []
    for ws in ls:
        cur = [ws[0]]
        for b, w in ws[1:]:
            pb = cur[-1][0]
            if b[0] < pb[2] - 50 or abs((b[1] + b[3]) / 2 - (pb[1] + pb[3]) / 2) > 45 or pb[2] < g - 20 and b[0] > g - 20 and b[0] - pb[2] > 40:
                split.append(cur); cur = []
            cur.append((b, w))
        split.append(cur)
    for ws in split:
        x0, y0, x1 = ws[0][0][0], min(b[1] for b, _ in ws), ws[-1][0][2]
        t = " ".join(w for _, w in ws)
        if y0 < 300 or re.search(r"CRITIQUE OF PURE|ANTINOMY\s*\d{3}$", t) and y0 < 3200 and len(t) < 60:
            continue
        if re.fullmatch(r"[{(]?\s*[AB8]\s?\d{3}\s*[})]?", t.strip()) or x1 - x0 < 200 and (x0 > 0.85 * W or x1 < 0.2 * W) and not re.search(r"[a-z]{3}", t):
            continue
        t = REFS.sub("", t).strip()
        side = "F" if x0 < g - 60 and x1 > g + 60 else "L" if x1 <= g + 60 else "R"
        votes = {"h": t}
        for k, c in P.items():
            b = best(t, c)
            if b: votes[k] = b
        tally = {}
        for k, v in votes.items():
            tally.setdefault(norm(v), []).append(k)
        top = max(tally.items(), key=lambda kv: (len(kv[1]), "vc" in kv[1] or "vf" in kv[1]))
        text = votes[top[1][0]] if top[1][0] != "h" else votes[next((k for k in top[1] if k != "h"), "h")]
        flag = "" if len(top[1]) >= 3 else " / ".join(f"{k}:{v}" for k, v in votes.items())
        text = REFS.sub("", text).strip()
        if text:
            page[side].append((y0, text, flag, x0, x1))
    for s in "LRF":
        page[s].sort()
        merged = []
        for r in page[s]:
            if merged and abs(r[0] - merged[-1][0]) < 30:
                a, b = sorted([merged[-1], r], key=lambda q: q[3])
                merged[-1] = (min(a[0], b[0]), a[1] + " " + b[1], a[2] or b[2], a[3], b[4])
            else:
                merged.append(r)
        page[s] = [r for r in merged if re.search(r"[a-z]{2}", r[1]) or re.search(r"[A-Z]{3}", r[1])
                   or re.fullmatch(r"(?:[IV]+\. )?(?:On the )?(?:Thesis|Antithesis|Proof)", r[1])]
    # the notes: the lowest run of full-width lines, and any short line below the columns' last (a note's last line,
    # the translator's notes set side by side)
    F = page["F"]
    tail = [r for r in F if r[0] > 0.55 * H]
    k = len(F)
    while k and F[k - 1][0] > 0.55 * H and (k == len(F) or F[k][0] - F[k - 1][0] < 400):
        k -= 1
    top = F[k][0] if k < len(F) else None
    notes = F[k:]
    page["F"] = F[:k]
    for s in "LR":
        col = page[s]
        keep = []
        for j, r in enumerate(col):
            gap = r[0] - col[j - 1][0] if j else 0
            if top is not None and r[0] > top - 20 or top is None and r[0] > 0.9 * H and gap > 200:
                notes.append(r)
            elif keep and keep[-1] is None:
                notes.append(r)
            else:
                keep.append(r)
        page[s] = keep
    page["N"] = sorted(notes)
    res[pdf] = page
    print(pdf, len(page["L"]), len(page["R"]), len(page["F"]), "flags", sum(bool(r[2]) for s in "LRFN" for r in page[s]), file=sys.stderr)
json.dump(res, open(Path(__file__).parent / "ant.json", "w"), ensure_ascii=False, indent=0)
