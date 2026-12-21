"""韩语语法检索器 — local Korean grammar search & reading server.

Two books are indexed as structured grammar entries (最新韩国语语法2 and
白峰子韩国语语法词典).  The third, 国语文法, is a Korean-language academic
grammar, so it is searched as pages / chapters instead of fake dictionary
entries.  Original scans are always the source of truth.

Run:  python app.py        (http://127.0.0.1:8765)
"""
from __future__ import annotations

import html
import json
import mimetypes
import os
import re
import sqlite3
import time
import unicodedata
from difflib import SequenceMatcher
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import product
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from common import BOOKS, BOOK_BY_ID, DATA_DIR, DB_PATH, ROOT, VERSION, connect, init_db, norm_text

STATIC_DIR = ROOT / "static"
HOST = os.environ.get("GRAMMAR_HOST", "127.0.0.1")
PORT = int(os.environ.get("GRAMMAR_PORT", "8765"))

# ---------------------------------------------------------------------------
# Corpus profile: headings, translations and concept mappings are data, not
# source code.  They are deliberately NOT shipped in this repository.
# Supply your own data/guoyu_toc.json, guoyu_back.json and guoyu_terms.json
# (schemas in examples/).  With no profile the app still starts; the system
# book simply has no chapter suggestions until you provide one.
# ---------------------------------------------------------------------------
def _load_profile(name: str, default):
    path = DATA_DIR / name
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


GUOYU_TOC = [tuple(row) for row in _load_profile("guoyu_toc.json", [])]
GUOYU_BACK = [tuple(row) for row in _load_profile("guoyu_back.json", [])]
# [Chinese query aliases, Korean search terms, chapter number or -1]
GUOYU_TERMS = [
    (list(row[0]), list(row[1]), int(row[2]))
    for row in _load_profile("guoyu_terms.json", [])
]
# Printed page where this corpus's bibliography/index back matter begins.
# Concept lookup ignores those pages so they do not dominate the results.
BACK_MATTER_PRINTED_START = 1431


def chapter_for(printed: int | None) -> dict | None:
    if not printed:
        return None
    cur = None
    for n, ko, zh, p in GUOYU_TOC:
        if printed >= p:
            cur = {"chapter_no": n, "chapter_ko": ko, "chapter_zh": zh, "chapter_page": p, "chapter_pdf": p + 4}
    return cur


def toc_public() -> list[dict]:
    return [{"chapter_no": n, "chapter_ko": ko, "chapter_zh": zh, "page": p, "pdf_page": p + 4} for n, ko, zh, p in GUOYU_TOC]


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------
_PAREN = re.compile(r"\(([^()]{1,8})\)")
RE_HAN = re.compile(r"[\u3400-\u9fff]")


def expand_variants(raw: str) -> list[str]:
    """Expand parenthesized optional forms; punctuation, spaces and hyphens are ignored."""
    raw = unicodedata.normalize("NFKC", raw or "").lower()
    variants = [raw]
    for _ in range(4):
        changed = False
        new = []
        for s in variants:
            m = _PAREN.search(s)
            if m:
                changed = True
                new.append(s[: m.start()] + s[m.end() :])
                new.append(s[: m.start()] + m.group(1) + s[m.end() :])
            else:
                new.append(s)
        variants = new
        if not changed:
            break
    out = []
    for s in variants:
        n = norm_text(s)
        if n and n not in out:
            out.append(n)
    return out[:16] or [""]


def token_variants(token: str) -> list[str]:
    out = expand_variants(token)
    # Lightweight intent normalisation for Chinese descriptions.
    raw = norm_text(token)
    if RE_HAN.search(raw):
        for s in list(out):
            if len(s) >= 3 and s.startswith("表示"):
                out.append(s[2:])
            elif len(s) >= 2 and s.startswith("表"):
                out.append("表示" + s[1:])
                if len(s) >= 3:
                    out.append(s[1:])
    res = []
    for v in out:
        if v and v not in res:
            res.append(v)
    return res


def phrase_variants(terms: list[list[str]]) -> list[str]:
    if len(terms) < 2:
        return []
    out = []
    for combo in product(*terms):
        s = "".join(combo)
        if len(s) >= 2 and s not in out:
            out.append(s)
            if len(out) >= 48:
                break
    return out


def guoyu_catalog_public() -> dict | None:
    """Bundled, hand-curated reading catalog for 国语文法 (no book scans).

    The file ships with the public source; it contains only original-language
    headings, a short batch of explicit grammar forms and normalized page / line
    references, never OCR pages or book images.
    """
    try:
        data = json.loads((STATIC_DIR / "guoyu_catalog.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("chapters"), list) else None


def bigrams(s: str) -> set[str]:
    return {s[i : i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def fuzzy_best(term: str, text: str) -> tuple[float, int]:
    if not term or len(term) < 3 or len(text) < len(term):
        return 0.0, -1
    m = len(term)
    qb = bigrams(term)
    best = (0.0, -1)
    for i in range(len(text) - m + 1):
        win = text[i : i + m]
        if len(qb & bigrams(win)) / len(qb) < 0.34:
            continue
        r = SequenceMatcher(None, term, win, autojunk=False).ratio()
        if r > best[0]:
            best = (r, i)
    return best


# ---------------------------------------------------------------------------
# Catalogue / public shapes
# ---------------------------------------------------------------------------
def book_public(book: dict) -> dict:
    keys = ("id", "title", "short_title", "subtitle", "pages", "printed_offset", "accent", "tint")
    return {k: book[k] for k in keys}


def get_stats(con: sqlite3.Connection) -> dict:
    out_books = []
    for book in BOOKS:
        bid = book["id"]
        counts = dict(con.execute("SELECT status,COUNT(*) FROM pages WHERE book_id=? GROUP BY status", (bid,)).fetchall())
        done = counts.get("done", 0)
        entries = 0
        if bid != "guoyu":
            try:
                entries = con.execute("SELECT COUNT(*) FROM entries WHERE book_id=?", (bid,)).fetchone()[0]
            except sqlite3.Error:
                entries = 0
        out_books.append({
            **book_public(book), "indexed_pages": done, "rendered_pages": sum(counts.values()),
            "failed_pages": counts.get("failed", 0), "queued_pages": counts.get("ready", 0),
            "coverage": round(done / book["pages"] * 100, 1) if book["pages"] else 0,
            "entries": entries, "kind": "system" if bid == "guoyu" else "entries",
            "chapters": len(GUOYU_TOC) if bid == "guoyu" else None,
        })
    total_done = sum(b["indexed_pages"] for b in out_books)
    total_pages = sum(b["pages"] for b in BOOKS)
    return {
        "books": out_books, "indexed_pages": total_done, "total_pages": total_pages,
        "coverage": round(total_done / total_pages * 100, 1) if total_pages else 0,
        "failed_pages": sum(b["failed_pages"] for b in out_books),
        "entries_total": sum(b["entries"] for b in out_books),
        "ocr_note": "结构条目与主题索引由 OCR 整理；讲解原文以扫描页为准。",
    }


def printed_of(bid: str, page_no: int) -> int | None:
    p = page_no - BOOK_BY_ID[bid]["printed_offset"]
    return p if p >= 1 else None


def entry_public(r: sqlite3.Row | dict) -> dict:
    d = dict(r)
    bid = d["book_id"]
    book = BOOK_BY_ID[bid]
    pr = printed_of(bid, d["page_start"])
    return {
        "id": d["id"], "book_id": bid, "book_title": book["short_title"], "accent": book["accent"],
        "title": d["title"], "type_label": d.get("type_label") or "", "summary": d.get("summary") or "",
        "page_no": d["page_start"], "page_end": d["page_end"], "printed": pr,
        "image_url": f"/pages/{bid}/{d['page_start']:04d}.jpg", "width": d["width"], "height": d["height"],
        "box": {"x1": d["pct_x1"], "y1": d["pct_y1"], "x2": d["pct_x2"], "y2": d["pct_y2"]},
        "char_len": d.get("char_len", 0),
    }


# ---------------------------------------------------------------------------
# Structured grammar-entry search
# ---------------------------------------------------------------------------
def search_entries(con: sqlite3.Connection, tokens: list[str], book_filter: str | None, limit: int) -> dict:
    terms = [token_variants(t) for t in tokens if norm_text(t)]
    phrases = phrase_variants(terms)
    groups = []
    alias_hits = []
    for book in BOOKS[:2]:
        bid = book["id"]
        if book_filter and book_filter != "all" and book_filter != bid:
            continue
        try:
            rows = con.execute(
                "SELECT id,book_id,title,title_norm,type_label,summary,search_norm,page_start,page_end,x1,y1,x2,y2,pct_x1,pct_y1,pct_x2,pct_y2,width,height,char_len FROM entries WHERE book_id=? ORDER BY entry_no",
                (bid,),
            ).fetchall()
        except sqlite3.Error:
            # A fresh clone has only the core `pages`/`lines` schema until the
            # optional entry-extraction step has been run on local books.
            rows = []
        modes = []
        for variants in terms:
            exact = any(any(v in (r["search_norm"] or "") for v in variants) for r in rows)
            modes.append("exact" if exact else "fuzzy")
        fuzzy = any(m == "fuzzy" for m in modes)
        scored = []
        for r in rows:
            title_n = r["title_norm"] or ""
            summary_n = norm_text(r["summary"] or "")
            body_n = r["search_norm"] or ""
            score = 0.0
            ok = True
            title_hits = 0
            for variants, mode in zip(terms, modes):
                if mode == "exact":
                    tv = [v for v in variants if v and v in title_n]
                    sv = [v for v in variants if v and v in summary_n]
                    bv = [v for v in variants if v and v in body_n]
                    if not bv:
                        ok = False
                        break
                    if tv:
                        best = max(tv, key=lambda v: (len(v), title_n.startswith(v)))
                        title_hits += 1
                        score += 210 + len(best) * 14
                        if norm_text(best) == title_n:
                            score += 95
                        elif title_n.startswith(best):
                            score += 40
                    elif sv:
                        best = max(sv, key=len)
                        score += 118 + len(best) * 7
                    else:
                        best = max(bv, key=lambda v: (body_n.count(v), len(v)))
                        score += 42 + len(best) * 5 + min(body_n.count(best), 5) * 8
                else:
                    # OCR-tolerant fallback, only for a token with no exact hit anywhere.
                    best = (0.0, 0.0)
                    for v in variants:
                        if not v:
                            continue
                        if len(v) >= 2:
                            ratio = SequenceMatcher(None, v, title_n, autojunk=False).ratio()
                            if ratio >= 0.72:
                                best = max(best, (ratio, 0.86))
                        if len(v) >= 3:
                            ratio, _ = fuzzy_best(v, body_n)
                            if ratio >= 0.76:
                                best = max(best, (ratio, 0.44))
                    if best[0] == 0:
                        ok = False
                        break
                    score += best[0] * 100 * best[1]
            if not ok:
                continue
            if phrases and not fuzzy:
                best_phrase = ""
                for p in phrases:
                    if p in title_n and len(p) > len(best_phrase):
                        best_phrase = p
                    elif p in body_n and len(p) > len(best_phrase) and not title_n:
                        best_phrase = p
                if best_phrase:
                    score += 85 + len(best_phrase) * 2
            scored.append((score, title_hits, r))
        # Prefer entries whose title carries the query; body-only matches follow.
        scored.sort(key=lambda x: (-x[0], -x[1], x[2]["page_start"], x[2]["id"]))
        results = []
        qterms = [v for variants in terms for v in variants if v]
        for score, _, r in scored[:limit]:
            item = entry_public(r)
            item["score"] = round(score, 1)
            item["match_type"] = "fuzzy" if fuzzy else "exact"
            # If the summary doesn't contain the query, find the most useful body line.
            blob = norm_text(item["title"] + item["summary"])
            snippet = ""
            if not any(v in blob for v in qterms):
                hit = con.execute(
                    "SELECT txt FROM entry_lines WHERE entry_id=? AND is_heading=0 ORDER BY id",
                    (r["id"],),
                ).fetchall()
                for h in hit:
                    hn = norm_text(h["txt"])
                    if any(v in hn for v in qterms):
                        s = re.sub(r"\s+", " ", h["txt"]).strip()
                        snippet = s if len(s) <= 158 else s[:148] + "…"
                        break
            item["hit_snippet"] = snippet
            results.append(item)
        groups.append({
            **book_public(book), "kind": "entries", "total": len(scored), "results": results,
            "match_type": "fuzzy" if fuzzy else "exact",
        })
        if not scored:
            try:
                qnorm = norm_text(" ".join(tokens))
                for a in con.execute("SELECT title,title_norm,type_label,page_no FROM redirects WHERE book_id=? AND title_norm=?", (bid, qnorm)).fetchall():
                    alias_hits.append({"book_id": bid, "book_title": book["short_title"], "title": a["title"], "type_label": a["type_label"], "page_no": a["page_no"], "printed": printed_of(bid, a["page_no"])})
            except sqlite3.Error:
                pass
    return {"groups": groups, "aliases": alias_hits, "terms": terms, "fuzzy": fuzzy}


# ---------------------------------------------------------------------------
# 《国语文法》: page / concept search over the Korean original
# ---------------------------------------------------------------------------
def guoyu_expansion(raw: str) -> tuple[list[str], list[dict]]:
    q = norm_text(raw)
    if not q or not RE_HAN.search(q):
        return [], []
    korean = []
    chapters = []
    for triggers, kos, chap in GUOYU_TERMS:
        # Single-character triggers ("体", "式") are too ambiguous as
        # substrings (具体/方式 are not 体/式). They only fire as a whole query.
        if any(
            (len(norm_text(t)) == 1 and q == norm_text(t))
            or (len(norm_text(t)) > 1 and norm_text(t) in q)
            for t in triggers
        ):
            for k in kos:
                if k not in korean:
                    korean.append(k)
            if chap and chap > 0:
                chapters.append(chap)
    # A specific ending type already maps to its own term; don't dilute it
    # with the hundreds of generic "ending" or "conjugation" mentions.
    if len(korean) > 1:
        for broad in ("어미", "활용"):
            if broad in korean:
                korean.remove(broad)
    # Also match the Chinese chapter titles themselves.
    for n, ko, zh, p in GUOYU_TOC:
        if len(q) >= 2 and (q in norm_text(zh) or norm_text(zh) in q):
            if n not in chapters:
                chapters.append(n)
    return korean, chapters


def search_guoyu(con: sqlite3.Connection, raw: str, tokens: list[str], limit: int) -> dict:
    t0 = time.time()
    pages = con.execute(
        "SELECT page_no,printed,width,height,norm_text FROM pages WHERE book_id='guoyu' AND status='done' AND norm_text IS NOT NULL AND norm_text!='' ORDER BY page_no"
    ).fetchall()
    matched_via = ""
    variants_by_token = [[v for v in expand_variants(t) if v] for t in tokens if norm_text(t)]
    ko_terms, chapters = guoyu_expansion(raw)

    def run(variant_groups: list[list[str]], phrase_bonus: bool = True, pool=None):
        hits = []
        all_terms = [v for g in variant_groups for v in g]
        for p in (pages if pool is None else pool):
            norm = p["norm_text"]
            score = 0.0
            ok = True
            for variants in variant_groups:
                counts = [norm.count(v) for v in variants if v and v in norm]
                if not counts:
                    ok = False
                    break
                score += min(sum(counts), 7) * 11 + max(len(v) for v in variants if v in norm) * 4
            if not ok:
                continue
            if phrase_bonus and len(variant_groups) > 1:
                for combo in product(*variant_groups):
                    s = "".join(combo)
                    if len(s) > 1 and s in norm:
                        score += 70
                        break
            # Slight preference for occurrences in the upper half / early positions.
            first = min((norm.find(v) for v in all_terms if v in norm), default=len(norm))
            score += max(0.0, 1 - first / max(len(norm), 1)) * 5
            hits.append((score, p))
        return hits

    hits = run(variants_by_token) if variants_by_token else []
    literal_total = len(hits)
    if not hits and ko_terms:
        ko_groups = [[norm_text(k)] for k in ko_terms if norm_text(k)]
        # multiple Korean synonyms: allow any mapped term
        mapped = []
        seen = set()
        # Do not let the bibliography / index dominate concept lookup.
        # BACK_MATTER_PRINTED_START marks the first back-matter page for this corpus.
        main_pages = [p for p in pages if p["printed"] and p["printed"] < BACK_MATTER_PRINTED_START]
        for g in ko_groups:
            for score, p in run([g], pool=main_pages):
                if p["page_no"] not in seen:
                    seen.add(p["page_no"])
                    mapped.append((score, p))
        hits = mapped
        matched_via = " / ".join(ko_terms)
    hits.sort(key=lambda x: (-x[0], x[1]["page_no"]))
    results = []
    for score, p in hits[:limit]:
        pg = p["page_no"]
        printed = p["printed"] or printed_of("guoyu", pg)
        w, h = p["width"] or 1400, p["height"] or 1971
        terms = [norm_text(k) for k in ko_terms] if matched_via else [v for g in variants_by_token for v in g]
        rows = con.execute("SELECT line_no,txt,norm,x1,y1,x2,y2 FROM lines WHERE book_id='guoyu' AND page_no=? ORDER BY line_no", (pg,)).fetchall()
        hit_rows = [r for r in rows if any(v and v in r["norm"] for v in terms)]
        snippets = []
        for r in hit_rows[:3]:
            s = re.sub(r"\s+", " ", r["txt"]).strip()
            if s and s not in snippets:
                snippets.append(s if len(s) <= 230 else s[:220] + "…")
        if not snippets and rows:
            s = re.sub(r"\s+", " ", rows[0]["txt"]).strip()
            if s:
                snippets.append(s)
        boxes = [{
            "line_no": r["line_no"], "x1": round(r["x1"] / w * 100, 2), "y1": round(r["y1"] / h * 100, 2),
            "x2": round(r["x2"] / w * 100, 2), "y2": round(r["y2"] / h * 100, 2), "text": r["txt"],
        } for r in hit_rows[:10]]
        focus = hit_rows[0] if hit_rows else (rows[0] if rows else None)
        results.append({
            "book_id": "guoyu", "page_no": pg, "printed": printed, "score": round(score, 1),
            "image_url": f"/pages/guoyu/{pg:04d}.jpg", "width": w, "height": h,
            "snippets": snippets, "boxes": boxes,
            "focus_y": round(((focus["y1"] + focus["y2"]) / 2) / h * 100, 2) if focus else 35.0,
            "chapter": chapter_for(printed), "matched_via": matched_via,
        })
    chapter_cards = [t for t in toc_public() if t["chapter_no"] in chapters]
    # literal Chinese hit count is kept separately; mapped results are a fallback.
    return {
        **book_public(BOOK_BY_ID["guoyu"]), "kind": "system", "total": len(hits),
        "results": results, "literal_total": literal_total, "matched_terms": ko_terms,
        "chapter_suggestions": chapter_cards, "took_ms": round((time.time() - t0) * 1000, 1),
    }


def search(con: sqlite3.Connection, query: str, book_filter: str | None = None, limit: int = 6) -> dict:
    t0 = time.time()
    raw = unicodedata.normalize("NFKC", query or "").strip()
    tokens = [t for t in raw.split() if norm_text(t)]
    out = {"query": query, "tokens": tokens, "groups": [], "aliases": [], "took_ms": 0, "limit": limit}
    if not tokens:
        return out
    if book_filter != "guoyu":
        found = search_entries(con, tokens, book_filter, limit)
        out["groups"] = found["groups"]
        out["aliases"] = found["aliases"]
        out["fuzzy"] = found["fuzzy"]
        out["entry_total"] = sum(g["total"] for g in out["groups"])
    out["system_group"] = None
    if not book_filter or book_filter in ("all", "guoyu"):
        out["system_group"] = search_guoyu(con, raw, tokens, max(4, min(limit, 8)))
    out["took_ms"] = round((time.time() - t0) * 1000, 1)
    return out


# ---------------------------------------------------------------------------
# Single entry + legacy page detail for the viewer
# ---------------------------------------------------------------------------
def entry_detail(con: sqlite3.Connection, entry_id: int) -> dict | None:
    r = con.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone()
    if not r:
        return None
    item = entry_public(r)
    rows = con.execute("SELECT page_no,line_no,section,is_heading,txt,x1,y1,x2,y2 FROM entry_lines WHERE entry_id=? ORDER BY id", (entry_id,)).fetchall()
    item["lines"] = [{
        "page_no": z["page_no"], "printed": printed_of(r["book_id"], z["page_no"]),
        "section": z["section"] or "", "is_heading": bool(z["is_heading"]), "text": z["txt"],
        "x1": z["x1"], "y1": z["y1"], "x2": z["x2"], "y2": z["y2"],
    } for z in rows]
    item["pages"] = sorted({z["page_no"] for z in rows} | {r["page_start"]})
    return item


def page_detail(con: sqlite3.Connection, book_id: str, page_no: int) -> dict | None:
    if book_id not in BOOK_BY_ID:
        return None
    row = con.execute("SELECT * FROM pages WHERE book_id=? AND page_no=?", (book_id, page_no)).fetchone()
    if not row:
        return None
    book = BOOK_BY_ID[book_id]
    pr = printed_of(book_id, page_no)
    return {
        "book": book_public(book), "page_no": page_no, "printed": pr, "pdf_page": page_no,
        "image_url": f"/pages/{book_id}/{page_no:04d}.jpg", "width": row["width"], "height": row["height"],
        "prev": page_no - 1 if page_no > 1 else None, "next": page_no + 1 if page_no < book["pages"] else None,
    }


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = f"KoreanGrammarSearch/{VERSION}"

    def log_message(self, fmt, *args):
        if os.environ.get("GRAMMAR_ACCESS_LOG"):
            super().log_message(fmt, *args)

    def _send(self, status: int, body: bytes, ctype: str, cache: str = "no-store"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, status=200):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _file(self, path: Path, cache="public, max-age=86400"):
        if not path.is_file():
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        try:
            stat = path.stat()
            etag = f'"{int(stat.st_mtime)}-{stat.st_size}"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", cache)
                self.end_headers()
                return
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache)
            self.send_header("ETag", etag)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            parsed = urlparse(self.path)
            path = unquote(parsed.path)
            qs = parse_qs(parsed.query)
            if path == "/api/stats":
                con = connect()
                try:
                    self._json(get_stats(con))
                finally:
                    con.close()
                return
            if path == "/api/toc/guoyu":
                self._json({"chapters": toc_public(), "back": [{"ko": k, "zh": z, "page": p, "pdf_page": p + 4} for k, z, p in GUOYU_BACK]})
                return
            if path == "/api/guoyu/catalog":
                catalog = guoyu_catalog_public()
                if catalog is None:
                    self._json({"error": "catalog not found"}, 404)
                else:
                    self._json(catalog)
                return
            if path == "/api/search":
                q = (qs.get("q") or [""])[0]
                book = (qs.get("book") or ["all"])[0]
                if book not in ("all", "latest", "baifeng", "guoyu"):
                    book = "all"
                try:
                    limit = max(1, min(int((qs.get("limit") or ["6"])[0]), 20))
                except ValueError:
                    limit = 6
                if len(q) > 200:
                    self._json({"error": "query too long"}, 400)
                    return
                con = connect()
                try:
                    self._json(search(con, q, book, limit))
                finally:
                    con.close()
                return
            m = re.fullmatch(r"/api/entry/(\d+)", path)
            if m:
                con = connect()
                try:
                    detail = entry_detail(con, int(m.group(1)))
                finally:
                    con.close()
                self._json(detail if detail is not None else {"error": "entry not found"}, 200 if detail is not None else 404)
                return
            m = re.fullmatch(r"/api/page/([a-z]+)/(\d+)", path)
            if m:
                con = connect()
                try:
                    detail = page_detail(con, m.group(1), int(m.group(2)))
                finally:
                    con.close()
                self._json(detail if detail is not None else {"error": "page not found"}, 200 if detail is not None else 404)
                return
            if path in ("/", "/index.html"):
                self._file(STATIC_DIR / "index.html", cache="no-cache")
                return
            if path.startswith("/static/"):
                rel = path[len("/static/") :]
                target = (STATIC_DIR / rel).resolve()
                if STATIC_DIR.resolve() not in target.parents:
                    self._send(403, b"Forbidden", "text/plain")
                    return
                cache = "no-cache" if target.suffix in (".js", ".css", ".html") else "public, max-age=86400"
                self._file(target, cache=cache)
                return
            if path.startswith("/pages/"):
                rel = path[len("/pages/") :]
                target = (DATA_DIR / "pages" / rel).resolve()
                if (DATA_DIR / "pages").resolve() not in target.parents:
                    self._send(403, b"Forbidden", "text/plain")
                    return
                self._file(target, cache="public, max-age=604800, immutable")
                return
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
                return
            self._send(404, "页面不存在".encode("utf-8"), "text/plain; charset=utf-8")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            import traceback
            traceback.print_exc()
            try:
                self._json({"error": f"server error: {exc}"}, 500)
            except Exception:
                pass

    def do_POST(self):
        self._send(405, b"Method not allowed", "text/plain")


def main():
    init_db().close()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"Korean grammar search running at http://{HOST}:{PORT}", flush=True)
    print(f"Database: {DB_PATH}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
