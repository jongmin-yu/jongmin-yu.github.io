#!/usr/bin/env python3
"""Build the Korean and English CV PDFs from the homepage data.

Reads data/profile.json and data/publications.json (falls back to
data/publications_manual.json) and writes cv/CV_Jongmin_Yu_KO.pdf and
cv/CV_Jongmin_Yu_EN.pdf with WeasyPrint. The layout follows the original
Word CVs. In the data, *text* marks italics.
"""
import hashlib
import html
import json
import re
from pathlib import Path

from weasyprint import HTML

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CV = ROOT / "cv"


def esc(s):
    return html.escape(s or "", quote=False)


def rich(s):
    """Escape text and turn *italic* spans into <i>."""
    parts = esc(s).split("*")
    return "".join(f"<i>{p}</i>" if i % 2 else p for i, p in enumerate(parts))


def link(url, text=None):
    return f'<a href="{esc(url)}">{esc(text or url)}</a>'


def photo_file(lang):
    """cv/photo_<lang>.jpg if present, otherwise the Korean CV photo."""
    name = f"photo_{lang}.jpg"
    return name if (CV / name).exists() else "photo_ko.jpg"


def load():
    profile = json.loads((DATA / "profile.json").read_text(encoding="utf-8"))
    pub_file = DATA / "publications.json"
    if pub_file.exists():
        pubs = json.loads(pub_file.read_text(encoding="utf-8")).get("items", [])
    else:
        pubs = json.loads((DATA / "publications_manual.json").read_text(encoding="utf-8"))
    # newest first; Python's sort is stable, so the CV order is kept within a year
    pubs = sorted(pubs, key=lambda p: -((p.get("year") or 0) * 100 + (p.get("month") or 0)))
    return profile, pubs


def items_html(items, bullet_sub=True, cls="entry"):
    out = []
    for it in items:
        out.append(f'<div class="{cls}">{rich(it["text"])}</div>')
        subs = it.get("sub") or []
        if subs:
            tag = "ul" if bullet_sub else "div"
            inner = "".join(f"<li>{rich(s)}</li>" if bullet_sub else f'<div class="subline">{rich(s)}</div>'
                            for s in subs)
            out.append(f'<{tag} class="sub">{inner}</{tag}>')
    return "\n".join(out)


BASE_CSS = """
@page { size: Letter; margin: 0.75in 0.85in 0.8in 0.85in;
        @bottom-center { content: counter(page); font-size: 9pt; color: #555; } }
* { box-sizing: border-box; }
body { margin: 0; color: #000; }
a { color: #0563c1; text-decoration: underline; }
.header { position: relative; min-height: 1.45in; }
.photo { position: absolute; top: -0.1in; right: 0; width: 0.98in; }
.rule { border: 0; border-top: 2.2pt solid #2f3a8f; margin: 10pt 0 14pt; }
h2 { font-size: 11pt; margin: 18pt 0 8pt; page-break-after: avoid; }
ul { margin: 2pt 0 4pt; padding-left: 0.62in; }
li { margin: 2pt 0; }
.entry { margin: 5pt 0 2pt 0.25in; }
.sub { margin-top: 1pt; }
.subline { margin: 1pt 0 1pt 1.0in; }
.apa { margin: 0 0 5pt 0.55in; padding-left: 0.45in; text-indent: -0.45in; }
"""

KO_CSS = BASE_CSS + """
body { font-family: "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR", sans-serif; font-size: 9.5pt; line-height: 1.45; }
i { font-family: "Arial", "Liberation Sans", "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR", sans-serif; }
.name { font-size: 19pt; font-weight: 700; letter-spacing: 0.12em; margin: 0.15in 0 14pt 0.25in; }
.headline { text-align: center; font-weight: 700; font-size: 9.5pt; margin: 3pt 0; padding-right: 1.1in; }
.contact { margin: 8pt 0 0 0.25in; }
h2 { font-family: "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR", sans-serif; }
h3 { font-family: "Times New Roman", "Liberation Serif", serif; font-size: 12pt; font-weight: 400; margin: 8pt 0 8pt 0.1in; }
.apa { font-size: 9pt; }
"""

EN_CSS = BASE_CSS + """
body { font-family: "Times New Roman", "Liberation Serif", "Nanum Myeongjo", "NanumMyeongjo", "Noto Serif CJK KR", serif; font-size: 11pt; line-height: 1.4; }
.name { font-size: 16pt; font-weight: 700; text-align: center; margin: 0.05in 1.1in 6pt; }
.headline { text-align: center; font-weight: 700; font-size: 10pt; margin: 2pt 1.1in; }
.contact { margin: 8pt 0 0 0; }
.contact span { display: inline-block; min-width: 2.2in; }
.entry { margin-left: 0.25in; }
h2 { font-size: 11.5pt; }
h3 { font-size: 11pt; font-weight: 400; margin: 8pt 0 8pt 0.1in; }
.apa { font-size: 10.5pt; }
"""


def build_ko(p, pubs):
    head = "".join(f'<div class="headline">{esc(h)}</div>' for h in p["headline"]["ko"])
    name = " ".join(p["name"]["ko"])
    phone = p.get("phone", {}).get("ko", "")
    journals = [x for x in pubs if x.get("kind") != "conference"]
    confs = [x for x in pubs if x.get("kind") == "conference"]
    body = f"""
<div class="header">
  <img class="photo" src="{photo_file('ko')}">
  <div class="name">{esc(name)}</div>
  {head}
  <div class="contact">연락처 : {esc(phone)}&nbsp; {link('mailto:' + p['email'], p['email'])}<br>
  홈페이지 : {link(p['homepage'])}</div>
</div>
<hr class="rule">
<h2>주 연구주제</h2>
<ul>{''.join(f'<li>{rich(t)}</li>' for t in p['themes']['ko'])}</ul>
<h2>학력</h2>
{items_html(p['education']['ko'])}
<h2>경력</h2>
{items_html(p['employment']['ko'], bullet_sub=False)}
<h2>대외활동</h2>
{items_html(p['activities']['ko'])}
<h2>학술논문</h2>
<h3>Published</h3>
{''.join(f'<div class="apa">{rich(x["apa"])}</div>' for x in journals)}
{('<h3>Conference Presentations</h3>' + ''.join(f'<div class="apa">{rich(x["apa"])}</div>' for x in confs)) if confs else ''}
<h2>정책보고서 및 연구용역</h2>
{items_html(p['projects']['ko'])}
<h2>수상경력</h2>
<ul>{''.join(f'<li>{rich(a["text"])}</li>' for a in p['awards']['ko'])}</ul>
"""
    return f"<html><head><meta charset='utf-8'><style>{KO_CSS}</style></head><body>{body}</body></html>"


def build_en(p, pubs):
    head = "".join(f'<div class="headline">{esc(h)}</div>' for h in p["headline"]["en"])
    phone = p.get("phone", {}).get("en", "")
    scholar = next((l["url"] for l in p.get("links", []) if "scholar" in l["url"]), "")
    journals = [x for x in pubs if x.get("kind") != "conference"]
    confs = [x for x in pubs if x.get("kind") == "conference"]
    apa = lambda x: x.get("apa_en") or x["apa"]
    body = f"""
<div class="header">
  <img class="photo" src="{photo_file('en')}">
  <div class="name">{esc(p['name']['en'])}</div>
  {head}
  <div class="contact"><span>Contact: {esc(phone)}</span> {link('mailto:' + p['email'], p['email'])}<br>
  Homepage: {link(p['homepage'])}<br>
  Research records in Google Scholar: {link(scholar)}</div>
</div>
<hr class="rule">
<h2>Research Interests</h2>
<ul>{''.join(f'<li>{rich(t)}</li>' for t in p['themes']['en'])}</ul>
<h2>Education</h2>
{items_html(p['education']['en'])}
<h2>Employment</h2>
{items_html(p['employment']['en'])}
<h2>Activities</h2>
{items_html(p['activities']['en'])}
<h2>Working Papers and Publications</h2>
<h3>&#10146; Published Academic Papers (peer-reviewed)</h3>
{''.join(f'<div class="apa">{rich(apa(x))}</div>' for x in journals)}
{('<h3>&#10146; Conference Presentations</h3>' + ''.join(f'<div class="apa">{rich(apa(x))}</div>' for x in confs)) if confs else ''}
<h3>&#10146; Funded Projects (all written in Korean)</h3>
{''.join(f'<div class="apa">{rich(x["text"])}</div>' for x in p['projects']['en'])}
<h2>Award Winning</h2>
<ul>{''.join(f'<li>{rich(a["text"])}</li>' for a in p['awards']['en'])}</ul>
"""
    return f"<html><head><meta charset='utf-8'><style>{EN_CSS}</style></head><body>{body}</body></html>"


def main():
    profile, pubs = load()
    CV.mkdir(exist_ok=True)
    for lang, builder in (("KO", build_ko), ("EN", build_en)):
        out = CV / f"CV_Jongmin_Yu_{lang}.pdf"
        doc = builder(profile, pubs)
        # PDF bytes differ between runs, so rebuild only when the content changed
        photo = CV / photo_file(lang.lower())
        digest = hashlib.sha256(doc.encode() + (photo.read_bytes() if photo.exists() else b"")
                                + Path(__file__).read_bytes()).hexdigest()
        stamp = CV / f".{lang.lower()}.sha256"
        if out.exists() and stamp.exists() and stamp.read_text().strip() == digest:
            print("up to date", out.relative_to(ROOT))
            continue
        HTML(string=doc, base_url=str(CV)).write_pdf(out)
        stamp.write_text(digest + "\n")
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
