#!/usr/bin/env python3
"""Add new press mentions to data/news.tsv (run weekly).

data/news.tsv holds one item per line: date, outlet, title, url (tab-separated).
The archive up to Sep 2026 came from the curated Excel list; this script adds
newer items found through Google News search (RSS). It keeps only items dated
after (newest existing date - LOOKBACK_DAYS), skips namesakes and obituaries,
and drops items whose title is already in the list.

To hide a wrong item for good, delete its line from news.tsv and add its URL
or a distinctive part of its title to data/news_exclude.txt.
"""
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEWS = ROOT / "data" / "news.tsv"
EXCLUDE = ROOT / "data" / "news_exclude.txt"
HEADER = "date\toutlet\ttitle\turl"

# every query names Hongik, which keeps out namesakes (lawyer, doctor, reporter, ...)
QUERIES = ['"유종민" 홍익대', '"유종민" 홍익대학교', '"유종민" 홍익대 교수']
LOOKBACK_DAYS = 14
PAUSE_SECONDS = 10   # Google News answers 429 to rapid requests
# Google News outlet names -> the names used in the archive
OUTLET_ALIASES = {
    "economychosun.com": "이코노미조선", "Chosunbiz": "조선비즈", "에너지경제신문": "에너지경제",
    "한경매거진": "한경비즈니스", "MBC 뉴스": "MBC", "KBS 뉴스": "KBS", "SBS 뉴스": "SBS",
}
KST = timezone(timedelta(hours=9))
# namesakes and items listed as excluded in the curated archive
SKIP_PATTERNS = [
    r"유종민\s*(기자|상무|대표|원장|변호사|관세사|앵커|PD)",
    r"YTN", r"부고", r"별세", r"인사\s*발령",
]


def log(msg):
    print(msg, file=sys.stderr)


def norm(s):
    return re.sub(r"[^0-9a-z가-힣]", "", (s or "").lower())


def read_news():
    rows = []
    if NEWS.exists():
        for line in NEWS.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) == 4 and parts[0] != "date":
                rows.append(parts)
    return rows


def read_exclude():
    if not EXCLUDE.exists():
        return []
    return [l.strip() for l in EXCLUDE.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]


def fetch(query):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (homepage news updater)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        outlet = (it.findtext("source") or "").strip()
        if outlet and title.endswith(" - " + outlet):
            title = title[: -len(" - " + outlet)].strip()
        try:
            day = parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST).date()
        except Exception:
            continue
        title = re.sub(r"^부동산 돋보기 ", "[부동산 돋보기] ", title)
        items.append([day.isoformat(), OUTLET_ALIASES.get(outlet, outlet), title,
                      (it.findtext("link") or "").strip()])
    return items


def is_duplicate(item, rows):
    key, day = norm(item[2]), date.fromisoformat(item[0])
    for r in rows:
        if r[3] == item[3]:
            return True
        k = norm(r[2])
        if not k:
            continue
        if k == key or (abs((date.fromisoformat(r[0]) - day).days) <= 10
                        and SequenceMatcher(None, k, key).ratio() >= 0.9):
            return True
    return False


def main():
    rows = read_news()
    excludes = read_exclude()
    newest = max((date.fromisoformat(r[0]) for r in rows), default=date.today() - timedelta(days=60))
    cutoff = newest - timedelta(days=LOOKBACK_DAYS)

    window = max(30, (date.today() - cutoff).days + 7)   # search period in days
    added = []
    for n, q in enumerate(QUERIES):
        if n:
            time.sleep(PAUSE_SECONDS)
        found = None
        for attempt in range(2):
            try:
                found = fetch(f"{q} when:{window}d")
                break
            except Exception as exc:
                log(f"Google News failed for {q!r}: {exc}")
                time.sleep(30)
        if found is None:
            continue
        for item in found:
            d, outlet, title, url = item
            if not title or not url or date.fromisoformat(d) < cutoff:
                continue
            text = f"{outlet} {title}"
            if any(re.search(p, text) for p in SKIP_PATTERNS):
                continue
            if any(x in url or x in title for x in excludes):
                continue
            if is_duplicate(item, rows + added):
                continue
            added.append(item)

    if not added:
        log("No new press items")
        return 0
    rows += added
    rows.sort(key=lambda r: r[0], reverse=True)   # stable: same-day order is kept
    clean = lambda s: s.replace("\t", " ").replace("\n", " ")
    NEWS.write_text(HEADER + "\n" + "".join("\t".join(clean(c) for c in r) + "\n" for r in rows),
                    encoding="utf-8")
    for r in added:
        log("added: " + " | ".join(r[:3]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
