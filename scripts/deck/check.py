"""Validate the Session 2 deck: one section per file (id = file name), aside last, <= 200 elements,
font sizes >= 24px, no <style>, no data: URIs, every /_blob/ url exists in blobs.json."""
import json, re, pathlib, sys
from html.parser import HTMLParser
HERE = pathlib.Path(__file__).parent; P = HERE / "project"
blobs = json.loads((HERE / "blobs.json").read_text())
known = {v for k in blobs.values() for v in k.values()}
deck = json.loads((P / "deck.json").read_text())
errs = []
css = (P / "deck.css").read_text()
for m in re.finditer(r"font-size:\s*([\d.]+)px", css):
    if float(m.group(1)) < 24: errs.append(f"deck.css font-size {m.group(1)}px")
class H(HTMLParser):
    def __init__(s): super().__init__(); s.n=0; s.tags=[]; s.sections=[]; s.depth=0; s.last_child=None
    def handle_starttag(s, t, a):
        s.n += 1; s.tags.append(t); d = dict(a)
        if t == "section": s.sections.append(d.get("id"))
        s.attrs = getattr(s, "attrs", []) + [d]
VOID = {"img","br","hr","input","meta","link"}
for sid in deck["order"]:
    f = P / "slides" / f"{sid}.html"; t = f.read_text()
    h = H(); h.feed(t)
    if h.sections != [sid]: errs.append(f"{sid}: sections {h.sections}")
    if h.n > 200: errs.append(f"{sid}: {h.n} elements")
    if "<style" in t or "data:" in t: errs.append(f"{sid}: style or data uri")
    if re.search(r"font-size", t): errs.append(f"{sid}: inline font-size")
    for u in re.findall(r"/_blob/[0-9a-f]+", t):
        if u not in known: errs.append(f"{sid}: unknown blob {u}")
    if re.search(r"(src|data-video)=\"(?!/_blob/)", t): errs.append(f"{sid}: non-blob url")
    body = t.rstrip()
    if not body.endswith("</aside>\n</section>") or t.count("<aside>") != 1: errs.append(f"{sid}: aside not last")
    for d in h.attrs:
        if "style" in d and re.search(r"font-size:\s*(\d+)px", d["style"]) and int(re.search(r"font-size:\s*(\d+)px", d["style"]).group(1)) < 24:
            errs.append(f"{sid}: small inline size")
files = {p.stem for p in (P / "slides").glob("*.html")}
if files != set(deck["order"]): errs.append("order/files mismatch")
print(len(deck["order"]), "slides;", "OK" if not errs else "\n".join(errs))
sys.exit(1 if errs else 0)
