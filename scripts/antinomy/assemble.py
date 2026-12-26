"""ant.json -> ant-draft.md: the Antinomy's two-column pages as one passage for hand.md (each conflict and each
observation: the left column across its pages, then the right)."""
import json, re, statistics
from pathlib import Path
HERE = Path(__file__).parent
K = Path("/Users/daniel/Projects/Anamnesis Editions/Kant - Critique of Pure Reason (1929)")
d = {int(k): v for k, v in json.load(open(HERE / "ant.json")).items()}
vocab = set(re.findall(r"[a-z]+", (K / "proofreading/reconciled.md").read_text().lower()))
dict_words = {w.strip().lower() for w in open("/usr/share/dict/words")}
adds = {}
for l in (K / "proofreading/margin-additions.txt").read_text().splitlines():
    f = l.split()
    if len(f) == 5 and 424 <= int(f[0]) <= 448:
        adds.setdefault(int(f[0]), []).append((float(f[1]), f"{f[2]} {f[3]}", f[4]))

UNITS = [
    ("c1", "####### First Conflict of the Transcendental Ideas", [(424, 0, 9e9), (425, 0, 9e9)]),
    ("o1", "####### Observation on the First Antinomy", [(426, 0, 9e9), (427, 0, 9e9), (428, 0, 9e9), (429, 0, 1621)]),
    ("c2", "####### Second Conflict of the Transcendental Ideas", [(429, 1621, 9e9), (430, 0, 9e9), (431, 0, 9e9)]),
    ("o2", "####### Observation on the Second Antinomy", [(432, 0, 9e9), (433, 0, 9e9), (434, 0, 9e9), (435, 0, 9e9), (436, 0, 1417)]),
    ("c3", "####### Third Conflict of the Transcendental Ideas", [(436, 1417, 9e9), (437, 0, 9e9), (438, 0, 9e9)]),
    ("o3", "####### Observation on the Third Antinomy", [(439, 0, 9e9), (440, 0, 9e9), (441, 0, 9e9), (442, 0, 1721)]),
    ("c4", "####### Fourth Conflict of the Transcendental Ideas", [(442, 1721, 9e9), (443, 0, 9e9), (444, 0, 1984)]),
    ("o4", "####### Observation on the Fourth Antinomy", [(444, 1984, 9e9), (445, 0, 9e9), (446, 0, 9e9), (447, 0, 9e9), (448, 0, 9e9)]),
]
MINOR = re.compile(r"^(Thesis|Antithesis|Proof|I\. On the Thesis|II\. On the Antithesis)$")
seen_pages, out, review = set(), [], []

def join(a, b):
    if not a:
        return b
    if a.endswith("-") and not a.endswith("--"):
        m1, m2 = re.search(r"([A-Za-z]+)-$", a), re.match(r"([A-Za-z]+)", b)
        if m1 and m2:
            w = (m1.group(1) + m2.group(1)).lower()
            if w in vocab or w in dict_words:
                return a[:-1] + b
            review.append(f"kept hyphen: {m1.group(1)}-{m2.group(1)}")
        return a + b
    if a.endswith("—"):
        return a + b
    return a + " " + b

for key, heading, spans in UNITS:
    out.append("")
    out.append(heading)
    for side in "LR":
        paras, cur = [], ""
        for p, lo, hi in spans:
            rows = [r for r in d[p][side] if lo <= r[0] < hi and not re.search(r"^(THE ANTINOMY|[A-Z ]{12,})$", r[1])]
            if not rows:
                continue
            left = sorted(r[3] for r in rows)[len(rows) // 4]
            refs = [(h * d[p]["H"], ref) for h, ref, s in adds.get(p, []) if s == side and lo <= h * d[p]["H"] + 260 < hi]
            at = {}
            for y, ref in refs:
                j = min(range(len(rows)), key=lambda j: abs(rows[j][0] - y))
                at.setdefault(j, []).append(ref)
            for j, (y, t, flag, x0, x1) in enumerate(rows):
                if p not in seen_pages:
                    seen_pages.add(p)
                    if cur:
                        cur += f" {{page {p}}} "
                    else:
                        paras.append(f"<!-- Page {p} -->")
                mark = "".join(f"⟦{r}⟧" for r in sorted(at.get(j, []), key=lambda r: r[0]))
                if flag:
                    review.append(f"{p}{side} {y}: {flag}")
                if MINOR.match(t.strip()):
                    if cur: paras.append(cur); cur = ""
                    paras.append("{minor} " + mark + t.strip())
                    continue
                if x0 - left > 30 and cur and not re.match(r"[a-z\[]", t) and re.search(r"[.?!:’”\")\]]$", cur):
                    paras.append(cur); cur = ""
                cur = join(cur, mark + t.strip()) if cur else mark + t.strip()
        if cur: paras.append(cur)
        out.extend(paras)
    out.append("% notes of " + key + ":")
    for p, lo, hi in spans:
        if hi == 9e9:
            for y, t, flag, *_ in d[p]["N"]:
                out.append(f"%N {p} {t}")
(HERE / "ant-draft.md").write_text("\n".join(out) + "\n")
(HERE / "ant-review.txt").write_text("\n".join(review) + "\n")
print(len(out), "lines;", len(review), "to review")
