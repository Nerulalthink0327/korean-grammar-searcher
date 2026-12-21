"""Build the searchable index for the three scanned Korean grammar books.

Usage (run with the project's Python environment):
    python indexer.py status
    python indexer.py render [--books latest,baifeng,guoyu] [--force]
    python indexer.py ocr [--workers 2] [--books ...] [--limit N] [--retry-failed]

`render` turns every PDF page into a web-size JPEG (the image shown on the site).
`ocr` recognizes those JPEGs with the validated Chinese+Korean fused pipeline and
stores text + line boxes in SQLite. OCR text is used for retrieval only; the
website always displays the original page image.
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone

from common import (BOOK_BY_ID, BOOKS, DATA_DIR, SOURCE_DIR, connect,
                    image_abs, image_rel, init_db, norm_text, printed_page)


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%m-%d %H:%M:%S')}] {msg}", flush=True)


def selected_books(spec: str | None) -> list[dict]:
    if not spec:
        return list(BOOKS)
    ids = [s.strip() for s in spec.split(",") if s.strip()]
    for i in ids:
        if i not in BOOK_BY_ID:
            raise SystemExit(f"Unknown book id: {i}. Choose from: {', '.join(BOOK_BY_ID)}")
    return [b for b in BOOKS if b["id"] in ids]


def load_toc(con, book: dict) -> int:
    """Store PDF bookmarks when present (they can help locate pages by PDF number)."""
    import pymupdf
    path = SOURCE_DIR / book["filename"]
    try:
        doc = pymupdf.open(str(path))
        toc = doc.get_toc()
        doc.close()
    except Exception as exc:  # missing bookmark is not fatal
        log(f"TOC unavailable for {book['id']}: {exc}")
        return 0
    con.execute("DELETE FROM toc WHERE book_id=?", (book["id"],))
    con.executemany(
        "INSERT INTO toc(book_id,ord,level,title,page_no) VALUES(?,?,?,?,?)",
        [(book["id"], i, int(lvl), str(title), int(page)) for i, (lvl, title, page) in enumerate(toc)],
    )
    return len(toc)


def _page_image(doc, page_index: int, target_w: int):
    """Return a resized RGB PIL image for a page, preferring the embedded scan."""
    from PIL import Image
    page = doc[page_index]
    im = None
    try:
        images = page.get_images(full=True)
        if images:
            # Usually the single, full-page scan. Pick the largest embedded image.
            largest = max(images, key=lambda x: int(x[2]) * int(x[3]))
            info = doc.extract_image(int(largest[0]))
            im = Image.open(io.BytesIO(info["image"]))
            im.load()
    except Exception:
        im = None
    if im is None:
        import pymupdf
        pix = page.get_pixmap(dpi=200, colorspace=pymupdf.csRGB, alpha=False)
        im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    if im.mode not in ("RGB", "L"):
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGB")
        else:
            im = im.convert("L")
    w, h = im.size
    if w != target_w:
        new_h = max(1, round(h * target_w / w))
        im = im.resize((target_w, new_h), Image.Resampling.LANCZOS)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


def cmd_render(args) -> None:
    import pymupdf
    con = init_db()
    for book in selected_books(args.books):
        bid = book["id"]
        pdf_path = SOURCE_DIR / book["filename"]
        if not pdf_path.exists():
            raise SystemExit(f"Source PDF not found: {pdf_path}")
        n_toc = load_toc(con, book)
        con.commit()
        doc = pymupdf.open(str(pdf_path))
        log(f"render {bid}: {doc.page_count} pages -> width {book['width']}px, toc={n_toc}")
        if doc.page_count != book["pages"]:
            log(f"WARNING: {bid} page count {doc.page_count} != metadata {book['pages']}")
        out_dir = DATA_DIR / "pages" / bid
        out_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        done = 0
        for i in range(doc.page_count):
            page_no = i + 1
            out = image_abs(bid, page_no)
            row = con.execute(
                "SELECT status,width,height FROM pages WHERE book_id=? AND page_no=?", (bid, page_no)
            ).fetchone()
            if row and row["status"] in ("done", "ocr_done", "failed") and out.exists() and not args.force:
                continue
            if out.exists() and row and row["status"] in ("done", "ocr_done") and not args.force:
                continue
            if out.exists() and not args.force and args.skip_existing:
                status = row["status"] if row else "ready"
                con.execute(
                    """INSERT INTO pages(book_id,page_no,printed,image,width,height,status)
                       VALUES(?,?,?,?,?,?,?)
                       ON CONFLICT(book_id,page_no) DO UPDATE SET
                         printed=excluded.printed,image=excluded.image,
                         width=excluded.width,height=excluded.height""",
                    (bid, page_no, printed_page(bid, page_no), image_rel(bid, page_no),
                     row["width"] if row else None, row["height"] if row else None, status),
                )
                continue
            im = _page_image(doc, i, int(book["width"]))
            im.save(out, "JPEG", quality=88, optimize=False, progressive=True, subsampling=1)
            w, h = im.size
            con.execute(
                """INSERT INTO pages(book_id,page_no,printed,image,width,height,status)
                   VALUES(?,?,?,?,?,?,'ready')
                   ON CONFLICT(book_id,page_no) DO UPDATE SET
                     printed=excluded.printed,image=excluded.image,width=excluded.width,height=excluded.height,
                     status=CASE WHEN pages.status IN ('done','ocr_done') THEN pages.status ELSE 'ready' END""",
                (bid, page_no, printed_page(bid, page_no), image_rel(bid, page_no), w, h),
            )
            # Release the write lock before decoding/resizing the next page.
            # A batched commit kept the lock for a whole 25-page render run,
            # starving concurrent OCR commits (and sometimes other renderers).
            con.commit()
            done += 1
            if done % 25 == 0 or page_no == doc.page_count:
                rate = done / max(time.time() - t0, 1e-6)
                log(f"  {bid}: {page_no}/{doc.page_count} rendered ({done} this run, {rate:.1f} p/s)")
        con.commit()
        doc.close()
    log("render complete")


# ---------------------------------------------------------------------------
# OCR workers
# ---------------------------------------------------------------------------
_ENGINES = None


def _worker_init():
    global _ENGINES
    # Keep logs clean; models live in the same cache as the earlier validated run.
    import logging
    logging.getLogger().setLevel(logging.ERROR)
    from ocr_engine import make_engines
    _ENGINES = make_engines()


def _worker_ocr(task):
    book_id, page_no = task
    t0 = time.time()
    try:
        from ocr_engine import ocr_image_bytes
        data = image_abs(book_id, page_no).read_bytes()
        lines, stats = ocr_image_bytes(*_ENGINES, data, with_boxes=True)
        return {"book_id": book_id, "page_no": page_no, "lines": lines,
                "stats": stats, "wall": round(time.time() - t0, 2), "error": None}
    except Exception as exc:
        return {"book_id": book_id, "page_no": page_no, "lines": None,
                "wall": round(time.time() - t0, 2),
                "error": f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}"}


def cmd_ocr(args) -> None:
    con = init_db()
    books = selected_books(args.books)
    ids = [b["id"] for b in books]
    qmarks = ",".join("?" for _ in ids)
    if args.retry_failed:
        con.execute(f"UPDATE pages SET status='ready',error=NULL WHERE status='failed' AND book_id IN ({qmarks})", ids)
        con.commit()
    rows = con.execute(
        f"SELECT book_id,page_no FROM pages WHERE status='ready' AND book_id IN ({qmarks}) ORDER BY book_id,page_no",
        ids,
    ).fetchall()
    # Follow display order rather than alphabetical id order.
    order = {b["id"]: i for i, b in enumerate(BOOKS)}
    tasks = sorted([(r["book_id"], r["page_no"]) for r in rows], key=lambda t: (order[t[0]], t[1]))
    if args.limit:
        tasks = tasks[: args.limit]
    total_pending = con.execute(f"SELECT COUNT(*) FROM pages WHERE status IN ('ready') AND book_id IN ({qmarks})", ids).fetchone()[0]
    log(f"OCR pending={len(tasks)} (ready total {total_pending}), workers={args.workers}")
    if not tasks:
        return
    t_start = time.time()
    finished = 0
    failures = 0
    latencies = []
    worker = None
    try:
        if args.workers <= 1:
            _worker_init()
            iterator = (_worker_ocr(t) for t in tasks)
        else:
            worker = ProcessPoolExecutor(max_workers=args.workers, initializer=_worker_init)
            iterator = None

        def handle(res):
            nonlocal finished, failures
            bid, page_no = res["book_id"], res["page_no"]
            if res["error"]:
                failures += 1
                con.execute("UPDATE pages SET status='failed',error=?,tries=tries+1 WHERE book_id=? AND page_no=?",
                            (res["error"][:1800], bid, page_no))
                log(f"  FAIL {bid} p{page_no}: {res['error'].splitlines()[0]}")
            else:
                lines = res["lines"]
                txts = [ln["txt"] for ln in lines]
                norm = norm_text("\n".join(txts))
                con.execute("DELETE FROM lines WHERE book_id=? AND page_no=?", (bid, page_no))
                con.executemany(
                    "INSERT INTO lines(book_id,page_no,line_no,txt,norm,x1,y1,x2,y2) VALUES(?,?,?,?,?,?,?,?,?)",
                    [(bid, page_no, i, ln["txt"], norm_text(ln["txt"]), ln["x1"], ln["y1"], ln["x2"], ln["y2"])
                     for i, ln in enumerate(lines)],
                )
                con.execute(
                    """UPDATE pages SET status='done',error=NULL,ocr_sec=?,line_count=?,char_count=?,norm_text=?,
                       tries=tries+1,indexed_at=? WHERE book_id=? AND page_no=?""",
                    (res["stats"].get("sec"), len(lines), sum(len(t) for t in txts), norm,
                     datetime.now(timezone.utc).isoformat(timespec="seconds"), bid, page_no),
                )
                latencies.append(res["wall"])
            con.execute(
                "UPDATE books SET indexed_pages=(SELECT COUNT(*) FROM pages WHERE pages.book_id=books.id AND pages.status='done'),updated_at=? WHERE id=?",
                (datetime.now(timezone.utc).isoformat(timespec="seconds"), bid),
            )
            con.commit()
            finished += 1
            if not res["error"] and (finished <= 3 or finished % 5 == 0 or finished == len(tasks)):
                elapsed = time.time() - t_start
                rate = finished / max(elapsed, 1e-6)
                eta = (len(tasks) - finished) / max(rate, 1e-6)
                log(f"  done {bid} p{page_no}: {len(lines)} lines, ocr {res['stats'].get('sec')}s wall {res['wall']}s "
                    f"| {finished}/{len(tasks)} elapsed {elapsed:.0f}s ETA {eta/60:.1f}min")

        if worker is not None:
            pending = set()
            it = iter(tasks)
            def submit_next():
                try:
                    pending.add(worker.submit(_worker_ocr, next(it)))
                except StopIteration:
                    pass
            for _ in range(args.workers * 2):
                submit_next()
            while pending:
                done_set, pending = wait(pending, return_when=FIRST_COMPLETED)
                for fut in done_set:
                    try:
                        handle(fut.result())
                    except Exception as exc:
                        log(f"  worker future failed: {exc}")
                    submit_next()
        else:
            for res in iterator:
                handle(res)
    finally:
        if worker is not None:
            worker.shutdown(wait=True, cancel_futures=True)
    elapsed = time.time() - t_start
    avg = sum(latencies) / max(len(latencies), 1)
    log(f"OCR batch complete: {finished-failures} ok, {failures} failed, elapsed {elapsed/60:.1f} min, avg {avg:.1f}s/page")


def cmd_status(args) -> None:
    con = connect()
    print(f"DB: {DATA_DIR / 'grammar.db'}")
    for book in BOOKS:
        bid = book["id"]
        counts = dict(con.execute("SELECT status,COUNT(*) FROM pages WHERE book_id=? GROUP BY status", (bid,)).fetchall())
        done = counts.get("done", 0)
        print(f"  {bid:8s} {book['title']}: total={sum(counts.values())}/{book['pages']} done={done} "
              f"ready={counts.get('ready',0)} pending={counts.get('pending',0)} failed={counts.get('failed',0)}")
        errs = con.execute("SELECT page_no,substr(error,1,160) e FROM pages WHERE book_id=? AND status='failed' LIMIT 3", (bid,)).fetchall()
        for e in errs:
            print(f"      p{e['page_no']}: {e['e']}")
    total = con.execute("SELECT COUNT(*) FROM pages WHERE status='done'").fetchone()[0]
    print(f"  indexed pages total: {total}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("status")
    r = sub.add_parser("render")
    r.add_argument("--books")
    r.add_argument("--force", action="store_true")
    r.add_argument("--skip-existing", action="store_true")
    o = sub.add_parser("ocr")
    o.add_argument("--books")
    o.add_argument("--workers", type=int, default=1)
    o.add_argument("--limit", type=int, default=0)
    o.add_argument("--retry-failed", action="store_true")
    args = ap.parse_args()
    if args.cmd == "init":
        con = init_db()
        for b in BOOKS:
            n = load_toc(con, b)
            log(f"{b['id']}: loaded {n} bookmarks")
        con.commit()
    elif args.cmd == "status":
        cmd_status(args)
    elif args.cmd == "render":
        cmd_render(args)
    elif args.cmd == "ocr":
        cmd_ocr(args)


if __name__ == "__main__":
    main()
