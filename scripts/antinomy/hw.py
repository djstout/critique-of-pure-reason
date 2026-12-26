import re, html, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import reconcile
base = next(iter(reconcile.HOCR)); path = reconcile.HOCR[base]
pages = path.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]
inv = {base + v: k for k, v in reconcile.PDF_OF[base].items()}
def lines(pdf):
    p = pages[inv[pdf]]
    W, H = map(int, re.search(r"bbox \d+ \d+ (\d+) (\d+)", p).groups())
    out = []
    for m in re.finditer(r'(?s)class="ocr_line"[^>]*title="([^"]*)"(.*?)(?=class="ocr_line"|$)', p):
        ws = [(tuple(int(x) for x in b.split()), html.unescape(w)) for b, w in
              re.findall(r'class="ocrx_word"[^>]*title="bbox (\d+ \d+ \d+ \d+)[^"]*"[^>]*>([^<]*)<', m.group(2))]
        ws = [(b, w) for b, w in ws if w.strip()]
        if ws: out.append(ws)
    return W, H, out
if __name__ == "__main__":
    for pdf in map(int, sys.argv[1:]):
        W, H, ls = lines(pdf)
        print(pdf, W, H)
        for ws in ls:
            print(f"  {ws[0][0][0]:5d}-{ws[-1][0][2]:5d} y{ws[0][0][1]:5d} {' '.join(w for _, w in ws)[:80]}")
