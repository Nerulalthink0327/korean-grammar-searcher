"""Turn the two entry-based books into a searchable grammar-entry index.

The scan is authoritative.  This script only groups the OCR lines that belong
to each visually detected entry; the website always opens the original scan.

  latest  : dark-green grammar boxes in 最新韩国语语法2
  baifeng : grey title boxes in 白峰子韩国语语法词典 (real entries only;
            the stacked "see p.xxx" pointer boxes are kept as aliases)
"""
from __future__ import annotations

import json
import re
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common import BOOKS, BOOK_BY_ID, DATA_DIR, PAGES_DIR, connect, init_db, norm_text

RE_HANGUL = re.compile(r"[\uac00-\ud7a3\u1100-\u11ff\u3130-\u318f]")

TYPE_LABELS = ["终结词尾", "连接词尾", "依存名词", "补助动词", "补助形容词", "惯用型", "形容词", "动词", "助词", "名词", "副词", "冠词", "数词", "代词", "感叹词"]
BAIFENG_HEADINGS = {"结构", "语义", "用法", "例句", "范畴", "补充说明", "说明", "语法", "形态", "意义", "用法说明", "语义特征", "注意", "用法和语义", "语义和用法"}
LATEST_HEADINGS = {"用法", "相关知识", "补充·深化", "补充深化", "补充•深化", "相关知识拓展", "相关知识·深化"}


def clean_title(raw: str) -> str:
    s = (raw or "").strip()
    s = s.strip("|¦│ ")
    # OCR sometimes prefixes a separator or a lone glyph from the vertical rule.
    s = re.sub(r"^[|¦│Ilㅣ1\s]+(?=[-(\uac00-\ud7a3\u1100-\u11ff\u3130-\u318f])", "", s)
    s = s.replace("〜", "~")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.strip("`'\"“”")
    # A trailing apostrophe is almost always a misread superscript numeral.
    s = re.sub(r"(?<=[\uac00-\ud7a3])['`]+$", "", s)
    return s


def title_key(raw: str) -> str:
    """Punctuation-insensitive form used only to reconcile two OCR passes."""
    s = norm_text(raw or "")
    return re.sub(r"[^0-9a-z\u3130-\u318f\u1100-\u11ff\uac00-\ud7a3]", "", s)


def clean_full_title(raw: str) -> str:
    """Clean the running-text OCR candidate for a green title band.

    Full-page OCR occasionally keeps the thin vertical rule, reads the dash as
    a Japanese long-vowel mark, or leaves a stray brace/apostrophe after a
    superscript.  Those are layout artefacts, not part of the grammar form.
    """
    s = clean_title(raw)
    s = re.sub(r"^[|¦│丨]+", "", s).strip()
    if s.startswith("ー"):
        s = "-" + s[1:]
    s = s.replace("︱", "-")
    s = re.sub(r"[\'`{}]+$", "", s).strip()
    return s


# Per-book editorial corrections are data, not source code.  This repository
# intentionally ships none: headings and other OCR-derived annotations from a
# copyrighted edition must stay in the owner's private, git-ignored data/.
# Optional private file: data/title_overrides.json
#   {"latest": {"3": "corrected heading", ...},
#    "baifeng": {"23": ["corrected heading", "entry type"], ...}}
def _load_title_overrides():
    path = DATA_DIR / "title_overrides.json"
    if not path.is_file():
        return {"latest": {}, "baifeng": {}}
    return json.loads(path.read_text(encoding="utf-8"))


_OVERRIDES = _load_title_overrides()
LATEST_TITLE_OVERRIDES = {int(k): str(v) for k, v in _OVERRIDES.get("latest", {}).items()}
BAIFENG_TITLE_OVERRIDES = {int(k): (str(v[0]), str(v[1])) for k, v in _OVERRIDES.get("baifeng", {}).items()}


def tidy_baifeng_title(s: str) -> str:
    """Repair recurrent glyph confusions in the Korean title recogniser."""
    s = clean_title(s)
    # This dictionary prints all three past-vowel allomorphs with ㅆ.
    s = s.replace("앗", "았")
    s = re.sub(r"(^|[-/(])있(?=/았/였)", r"\1었", s)
    # ㄴ at the beginning of an allomorph chain is easily read as 니, and the
    # initial ㄹ of -(으)ㄹ is easily split as 리 by the recogniser.
    s = s.replace("리/을", "ㄹ/을")
    s = s.replace("는/니/은", "는/ㄴ/은")
    s = s.replace("ㄴ/ㄴ/은", "는/ㄴ/은")
    s = s.replace("는/ㄴ//ㄹ/을", "는/ㄴ/은/ㄹ/을")
    s = s.replace("민/ㄹ/을", "은/ㄹ/을")
    s = s.replace("아/아/(이)여", "야/아/(이)여")
    s = s.replace("을털이", "을 터이")
    return s


def box_key(x: dict) -> str:
    return f"{x['page']}:{x['y1']}:{x['y2']}"


def baifeng_title_from_reocr(rec: dict | None, fallback: str = "") -> str:
    if rec:
        cand = []
        for r in rec.get("ko", []):
            if RE_HANGUL.search(r["t"]):
                cand.append(r)
        if cand:
            # The grammar form is the first recognised Hangul line from the top.
            cand.sort(key=lambda r: r.get("y", 0))
            return clean_title(cand[0]["t"])
    return clean_title(fallback)


def baifeng_type_from_reocr(rec: dict | None, fallback: str = "") -> str:
    def find(s: str) -> str:
        for lab in TYPE_LABELS:
            if lab in (s or ""):
                return lab
        return ""
    if rec:
        for r in rec.get("zh", []):
            lab = find(r["t"])
            if lab:
                return lab
    for lab in TYPE_LABELS:
        if (fallback or "").endswith(lab):
            return lab
    return find(fallback)


def page_dimensions() -> dict[tuple[str, int], tuple[int, int]]:
    out = {}
    for b in BOOKS:
        from PIL import Image
        for f in (PAGES_DIR / b["id"]).glob("*.jpg"):
            with Image.open(f) as im:
                out[(b["id"], int(f.stem))] = im.size
    return out


def load_lines(con) -> dict[tuple[str, int], list[dict]]:
    out = defaultdict(list)
    for r in con.execute("SELECT book_id,page_no,line_no,txt,norm,x1,y1,x2,y2 FROM lines ORDER BY book_id,page_no,line_no"):
        out[(r["book_id"], r["page_no"])].append(dict(r))
    return out


def meaningful(txt: str) -> bool:
    s = (txt or "").strip()
    if not s:
        return False
    if re.fullmatch(r"[\dIVXivx\-—=~*·\s]{1,10}", s):
        return False
    return True


def collect_body(x: dict, nxt: dict | None, lines, dims) -> list[dict]:
    """OCR lines after this title box and before the next title box."""
    bid = x["book"]
    out = []
    last_page = nxt["page"] if nxt else x["page"]
    for p in range(x["page"], last_page + 1):
        for l in lines.get((bid, p), []):
            cy = (l["y1"] + l["y2"]) / 2
            if p == x["page"] and cy <= x["y2"]:
                continue
            if nxt and p == nxt["page"] and cy >= nxt["y1"]:
                continue
            if p > x["page"]:
                h = dims.get((bid, p), (0, 2200))[1]
                # running header / scanned page number on continuation pages
                if cy < 170 or cy > h * 0.935:
                    continue
            txt = l["txt"].strip()
            if not meaningful(txt):
                continue
            out.append(l)
    return out


def sectioned(body: list[dict], allowed: set[str]) -> list[dict]:
    sec = ""
    out = []
    for l in body:
        s = l["txt"].strip().strip("：: ")
        if s in allowed:
            sec = s
            out.append({**l, "section": sec, "is_heading": True})
        else:
            out.append({**l, "section": sec, "is_heading": False})
    return out


def make_summary_from_sections(rows: list[dict], primary=("语义", "意义", "含义", "用法", "说明", "语义特征")) -> str:
    def block(heads):
        vals = []
        for r in rows:
            if r["is_heading"] or r["section"] not in heads:
                continue
            line = r["txt"].strip()
            # In 白峰子 the numbered examples follow the explanation inside
            # the same “语义” section.  They begin with an untranslated Korean
            # sentence (no Hanja); keep the definition and stop before them.
            if vals and not re.search(r"[\u4e00-\u9fff]", line):
                break
            vals.append(line)
        return "".join(vals)
    text = ""
    for h in primary:
        text = block({h})
        if text:
            break
    if not text:
        vals = [r["txt"].strip() for r in rows if not r["is_heading"]]
        text = "".join(vals[:2])
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 130:
        cut = text[:130]
        # Prefer ending at a sentence boundary when there is a reasonable one.
        m = max(cut.rfind("。"), cut.rfind("！"), cut.rfind("？"))
        text = cut[: m + 1] if m >= 45 else cut.rstrip() + "…"
    return text


def rebuild():
    t0 = time.time()
    con = init_db()
    con.executescript(
        """
        DROP TABLE IF EXISTS entry_lines;
        DROP TABLE IF EXISTS entries;
        DROP TABLE IF EXISTS redirects;
        CREATE TABLE entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL,
            entry_no INTEGER NOT NULL,
            title TEXT NOT NULL,
            title_norm TEXT NOT NULL,
            type_label TEXT DEFAULT '',
            summary TEXT DEFAULT '',
            search_norm TEXT NOT NULL,
            body_text TEXT DEFAULT '',
            page_start INTEGER NOT NULL,
            page_end INTEGER NOT NULL,
            x1 REAL, y1 REAL, x2 REAL, y2 REAL,
            pct_x1 REAL, pct_y1 REAL, pct_x2 REAL, pct_y2 REAL,
            width INTEGER, height INTEGER,
            char_len INTEGER DEFAULT 0,
            line_count INTEGER DEFAULT 0,
            UNIQUE(book_id, entry_no)
        );
        CREATE INDEX idx_entries_book ON entries(book_id, entry_no);
        CREATE TABLE entry_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_id INTEGER NOT NULL,
            book_id TEXT NOT NULL,
            page_no INTEGER NOT NULL,
            line_no INTEGER NOT NULL,
            section TEXT DEFAULT '',
            is_heading INTEGER DEFAULT 0,
            txt TEXT NOT NULL,
            norm TEXT DEFAULT '',
            x1 REAL, y1 REAL, x2 REAL, y2 REAL
        );
        CREATE INDEX idx_entry_lines_entry ON entry_lines(entry_id, id);
        CREATE TABLE redirects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL,
            title TEXT NOT NULL,
            title_norm TEXT NOT NULL,
            type_label TEXT DEFAULT '',
            page_no INTEGER NOT NULL,
            box_pct TEXT DEFAULT ''
        );
        CREATE INDEX idx_redirects_norm ON redirects(title_norm);
        """
    )
    lines = load_lines(con)
    dims = page_dimensions()
    cache_path = DATA_DIR / "title_reocr.json"
    reocr = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    stats = {}

    def insert_line(eid, bid, l, section, heading):
        con.execute(
            "INSERT INTO entry_lines(entry_id,book_id,page_no,line_no,section,is_heading,txt,norm,x1,y1,x2,y2) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (eid, bid, l["page_no"], l["line_no"], section, int(bool(heading)), l["txt"], l["norm"], l["x1"], l["y1"], l["x2"], l["y2"]),
        )

    # ---------------- latest: every dark-green box is a real entry ----------
    bid = "latest"
    raw = json.loads((DATA_DIR / "header_bands_raw.json").read_text())["latest"]
    boxes = [x for x in raw if x["r"] < 95 and x["maxw"] >= 900 and x["bh"] >= 100 and x["page"] >= 25]
    boxes = [dict(x, book=bid) for x in boxes]
    books = {bid: boxes}

    # ---------------- baifeng: grey boxes, including pointer aliases ---------
    bid2 = "baifeng"
    raw2 = json.loads((DATA_DIR / "baifeng_boxes.json").read_text())
    boxes2 = [dict(x, book=bid2) for x in raw2 if 85 <= x["page"] <= 608 and x["bw"] < 1300]
    books[bid2] = boxes2

    for bid in ["latest", "baifeng"]:
        boxes = sorted(books[bid], key=lambda x: (x["page"], x["y1"]))
        conf = BOOK_BY_ID[bid]
        main_n = alias_n = 0
        for i, x in enumerate(boxes):
            p = x["page"]
            page_lines = lines.get((bid, p), [])
            inside = [l for l in page_lines if x["y1"] + 2 <= (l["y1"] + l["y2"]) / 2 <= x["y2"] - 2]
            rec = reocr.get(bid, {}).get(box_key(x))
            if bid == "latest":
                # Full-page OCR already preserves the title + Chinese gloss well.
                # Prefer the targeted Korean re-OCR when it is available.
                first = ""
                candidates = [l for l in inside if (l["y2"] - l["y1"]) >= 55]
                if candidates:
                    title_line = max(candidates, key=lambda l: (l["y2"] - l["y1"], -l["y1"]))
                    first = title_line["txt"]
                    other = [l for l in inside if l is not title_line]
                else:
                    other = inside
                full_title = clean_full_title(first)
                title = full_title
                if rec:
                    ko_cand = [r for r in rec.get("ko", []) if RE_HANGUL.search(r["t"]) and len(r["t"].strip()) > 1]
                    if ko_cand:
                        # targeted re-OCR is much better at superscript numerals/spacing
                        ko_cand.sort(key=lambda r: r.get("y", 0))
                        title2 = clean_full_title(ko_cand[0]["t"])
                        if len(norm_text(title2)) >= 1:
                            title = title2
                        # Restore a dropped prefix/suffix such as -게 / -고 / -는
                        # only when the full-page reading is a clean superset.
                        # Noise such as "-게15" or "-게²2" is rejected because
                        # the extra trailing characters are digits/artefacts.
                        rk, fk = title_key(title2), title_key(full_title)
                        if (
                            full_title.startswith("-")
                            and fk
                            and rk
                            and len(fk) > len(rk)
                            and (fk.startswith(rk) or fk.endswith(rk))
                            and not re.search(r"\d$", fk[len(rk):] if fk.startswith(rk) else fk[:-len(rk)])
                            and not re.search(r"[A-Za-zわち]", full_title)
                        ):
                            title = full_title
                        elif full_title.startswith("-") and fk == rk and len(full_title) >= len(title2):
                            title = full_title
                # Entry numbers follow visual order; the same counter used for
                # insertion gives a stable key for the checked overrides.
                title = LATEST_TITLE_OVERRIDES.get(main_n + 1, title)
                # second pass: definition is all small lines inside the box
                defs = [l["txt"].strip() for l in other if (l["y2"] - l["y1"]) < 60 and (x["y2"] - x["y1"]) >= 100]
                # exclude page running header accidentally intersecting top-right
                summary = re.sub(r"\s+", "", "".join(t for t in defs if not re.fullmatch(r"[A-Za-z|ㅣ]{1,2}", t)))
                type_label = ""
            else:
                full_inside = " ".join(l["txt"] for l in inside)
                title = baifeng_title_from_reocr(rec, full_inside)
                type_label = baifeng_type_from_reocr(rec, full_inside)
                title = tidy_baifeng_title(title)
                summary = ""
            nxt = boxes[i + 1] if i + 1 < len(boxes) else None
            body = collect_body(x, nxt, lines, dims)
            headings = BAIFENG_HEADINGS if bid == "baifeng" else LATEST_HEADINGS
            rows = sectioned(body, headings)
            real_body = [r for r in rows if not r["is_heading"] and len(r["txt"].strip()) >= 2]
            if bid == "baifeng" and not real_body:
                # Stacked grey pointer boxes are see-also pointers rather than
                # entries.  Their tiny strikethrough/shadow titles are too
                # noisy for OCR to index reliably, so keep them out of search.
                alias_n += 1
                continue
            if bid == "baifeng":
                # Apply visually checked readings after the redirect test, so
                # every override still needs a real body.
                ov = BAIFENG_TITLE_OVERRIDES.get(main_n + 1)
                if ov:
                    title, type_label = ov
            if not title or not norm_text(title):
                continue
            if bid == "baifeng":
                # some OCR'd heading variants are not in the small allow-list
                for r in rows:
                    s = r["txt"].strip().strip("：: ")
                    if len(s) <= 8 and s in BAIFENG_HEADINGS:
                        r["is_heading"] = True
                        r["section"] = s
                summary = make_summary_from_sections(rows)
            body_text = "\n".join(r["txt"] for r in rows)
            tn = norm_text(title)
            search_norm = tn + "\n" + norm_text(summary) + "\n" + "".join(norm_text(r["txt"]) for r in rows)
            w, h = dims.get((bid, p), (conf["width"], 2100))
            main_n += 1
            cur = con.execute(
                """INSERT INTO entries(book_id,entry_no,title,title_norm,type_label,summary,search_norm,body_text,
                   page_start,page_end,x1,y1,x2,y2,pct_x1,pct_y1,pct_x2,pct_y2,width,height,char_len,line_count)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (bid, main_n, title, tn, type_label, summary, search_norm, body_text,
                 p, rows[-1]["page_no"] if rows else p, x["x1"], x["y1"], x["x2"], x["y2"],
                 round(x["x1"] / w * 100, 2), round(x["y1"] / h * 100, 2), round(x["x2"] / w * 100, 2), round(x["y2"] / h * 100, 2),
                 w, h, len(body_text), len(rows)),
            )
            eid = cur.lastrowid
            for r in rows:
                insert_line(eid, bid, r, r["section"], r["is_heading"])
        stats[bid] = {"entries": main_n, "aliases": alias_n}
        con.commit()
        print(bid, stats[bid], "elapsed", round(time.time() - t0, 1), flush=True)

    con.execute("INSERT INTO meta(key,value) VALUES('entries_built_at',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (time.strftime("%Y-%m-%d %H:%M:%S"),))
    con.commit()
    print("DONE", stats, "elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    rebuild()
