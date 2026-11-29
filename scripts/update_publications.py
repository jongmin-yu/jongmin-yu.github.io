#!/usr/bin/env python3
"""Refresh data/publications.json.

data/publications_manual.json (copied from the Hongik faculty page) is the base
list. Citation counts, URLs and metrics are added from:
  1. Google Scholar via the `scholarly` package (best effort; Google may block
     datacenter IPs such as GitHub runners).
  2. OpenAlex (official, free API) when an ORCID is set in data/profile.json.

If every source fails, the previous citation counts are reused and the script
exits 0, so a temporary block never wipes the site. To add a paper by hand,
append it to publications_manual.json.
"""
import json
import re
import signal
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "data" / "profile.json"
MANUAL = ROOT / "data" / "publications_manual.json"   # list copied from the faculty page
OUT = ROOT / "data" / "publications.json"

FILL_DETAILS = False     # fetch authors per paper (many more requests, higher block risk)
SLEEP_SECONDS = 1.5      # pause between per-paper requests
SCHOLAR_BUDGET = 600     # seconds; give up on Google Scholar after this and keep old data
MATCH_THRESHOLD = 0.85   # fuzzy title similarity to treat two entries as the same paper
APPEND_UNMATCHED = False # True: also list fetched papers that are not in the manual list
BASE_SOURCE = "Hongik Univ. faculty page"


def log(msg):
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------- Scholar
def from_scholar(scholar_id):
    try:
        from scholarly import scholarly
    except ImportError as exc:
        log(f"scholarly could not be imported ({exc}); skipping Google Scholar")
        return None

    scholarly.set_retries(2)
    scholarly.set_timeout(20)
    log("Contacting Google Scholar...")
    author = scholarly.search_author_id(scholar_id)
    author = scholarly.fill(author, sections=["basics", "indices", "publications"])

    items = []
    for pub in author.get("publications", []):
        bib = pub.get("bib", {})
        if FILL_DETAILS:
            try:
                pub = scholarly.fill(pub)
                bib = pub.get("bib", bib)
                time.sleep(SLEEP_SECONDS)
            except Exception as exc:  # keep the basic record
                log(f"detail fetch failed for {bib.get('title', '?')[:40]}: {exc}")
        pub_id = pub.get("author_pub_id")
        link = pub.get("pub_url") or (
            f"https://scholar.google.com/citations?view_op=view_citation&hl=en"
            f"&user={scholar_id}&citation_for_view={pub_id}" if pub_id else ""
        )
        year = bib.get("pub_year")
        items.append({
            "title": bib.get("title", "").strip(),
            "authors": bib.get("author", "").replace(" and ", ", "),
            "venue": bib.get("citation") or bib.get("journal") or bib.get("venue") or "",
            "year": int(year) if str(year).isdigit() else None,
            "citations": int(pub.get("num_citations") or 0),
            "url": link,
        })

    return {
        "source": "Google Scholar",
        "metrics": {
            "citations": author.get("citedby"),
            "h_index": author.get("hindex"),
            "i10_index": author.get("i10index"),
        },
        "items": [i for i in items if i["title"]],
    }


# --------------------------------------------------------------- OpenAlex
def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "academic-homepage-updater"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def from_openalex(orcid):
    orcid = orcid.strip().replace("https://orcid.org/", "")
    base = "https://api.openalex.org"
    author = _get_json(f"{base}/authors/orcid:{urllib.parse.quote(orcid)}")
    stats = author.get("summary_stats", {})

    items, page = [], 1
    while True:
        qs = urllib.parse.urlencode({
            "filter": f"author.id:{author['id']}",
            "per-page": 100,
            "page": page,
            "select": "title,publication_year,cited_by_count,doi,id,authorships,primary_location",
        })
        data = _get_json(f"{base}/works?{qs}")
        for w in data.get("results", []):
            names = [a["author"]["display_name"] for a in w.get("authorships", [])]
            if len(names) > 8:
                names = names[:8] + ["et al."]
            src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
            items.append({
                "title": (w.get("title") or "").strip(),
                "authors": ", ".join(names),
                "venue": src,
                "year": w.get("publication_year"),
                "citations": w.get("cited_by_count") or 0,
                "url": w.get("doi") or w.get("id") or "",
            })
        if len(data.get("results", [])) < 100:
            break
        page += 1

    return {
        "source": "OpenAlex",
        "metrics": {
            "citations": author.get("cited_by_count"),
            "h_index": stats.get("h_index"),
            "i10_index": stats.get("i10_index"),
        },
        "items": [i for i in items if i["title"]],
    }


# ------------------------------------------------------------------ merge
def norm(s):
    return re.sub(r"[^0-9a-z가-힣]", "", (s or "").lower())


def title_keys(title):
    """Normalized variants of a title: as is, without a leading [tag], and
    split into the Korean part and the parenthesized English part."""
    t = re.sub(r"^\s*\[[^\]]*\]\s*", "", title or "")
    keys = {norm(title), norm(t)}
    m = re.match(r"^(.*?)\s*\(([^()]{15,})\)\s*$", t)
    if m:
        keys.update({norm(m.group(1)), norm(m.group(2))})
    return [k for k in keys if k]


def similar(a, b):
    if min(len(a), len(b)) >= 12 and (a in b or b in a):
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def merge(manual, fetched):
    """Keep the manual list (from the faculty page) as the base.

    Each manual entry is matched to a fetched entry by fuzzy title match; the
    fetched citation count / URL / authors are copied in. Fetched entries with
    no match are appended when APPEND_UNMATCHED is True.
    """
    out, used, dup = [], set(), set()
    for m in manual:
        keys = title_keys(m.get("title")) + title_keys(m.get("title_en"))
        best_i, best_score = None, 0.0
        for i, f in enumerate(fetched):
            fks = title_keys(f.get("title"))
            if not fks:
                continue
            score = max(similar(k, fk) for k in keys for fk in fks)
            if score >= MATCH_THRESHOLD:
                dup.add(i)          # another version of a listed paper: never append it
            if i in used:
                continue
            if score > best_score:
                best_i, best_score = i, score
        item = dict(m)
        if best_i is not None and best_score >= MATCH_THRESHOLD:
            f = fetched[best_i]
            used.add(best_i)
            item["citations"] = f.get("citations") or 0
            item["url"] = m.get("url") or f.get("url") or ""
            if f.get("authors") and not item.get("authors"):
                item["authors"] = f["authors"]
        out.append(item)
    if APPEND_UNMATCHED:
        out.extend(f for i, f in enumerate(fetched) if i not in used and i not in dup)
    return out


# ------------------------------------------------------------------- main
def main():
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    scholar_id = (profile.get("scholar_id") or "").strip()
    orcid = (profile.get("orcid") or "").strip()
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else []
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

    result = None
    if scholar_id:
        def _timeout(signum, frame):
            raise TimeoutError(f"no answer within {SCHOLAR_BUDGET} s")
        signal.signal(signal.SIGALRM, _timeout)
        signal.alarm(SCHOLAR_BUDGET)
        try:
            result = from_scholar(scholar_id)
        except Exception as exc:
            log(f"Google Scholar failed: {exc}")
        finally:
            signal.alarm(0)
    if (not result or not result["items"]) and orcid:
        try:
            result = from_openalex(orcid)
        except Exception as exc:
            log(f"OpenAlex failed: {exc}")
    online = bool(result and result["items"])

    # When no source answered, reuse the previous file so earlier citation
    # counts and URLs are not lost.
    fetched = result["items"] if online else old.get("items", [])
    metrics = result["metrics"] if online else old.get("metrics", {})
    source = f"{BASE_SOURCE} · {result['source']}" if online else (old.get("source") or BASE_SOURCE)

    items = merge(manual, fetched) if manual else fetched
    if not items:
        log("Nothing to write; keeping the existing publications.json")
        return 0

    new = {"source": source, "metrics": metrics, "items": items}
    if all(old.get(k) == v for k, v in new.items()):
        log("No changes")
        return 0

    ordered = {"updated": date.today().isoformat(), **new}
    OUT.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log(f"Wrote {len(items)} items ({'online: ' + result['source'] if online else 'offline'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
