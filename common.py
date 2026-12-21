"""Shared configuration, book metadata and SQLite helpers."""
from __future__ import annotations

import os
import sqlite3
import sys
import unicodedata
from pathlib import Path

# In a PyInstaller one-file build, bundled data lives under sys._MEIPASS.
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
DATA_DIR = Path(os.environ.get("GRAMMAR_DATA_DIR", ROOT / "data"))
VERSION_FILE = ROOT / "VERSION"
VERSION = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.is_file() else "0.0.0+dev"
DB_PATH = DATA_DIR / "grammar.db"
PAGES_DIR = DATA_DIR / "pages"
# Put your own, lawfully obtained source PDFs here, or point GRAMMAR_SRC_DIR
# at the folder that contains them. No PDFs are distributed with this repository.
SOURCE_DIR = Path(os.environ.get("GRAMMAR_SRC_DIR", ROOT / "source_books"))

# width is the web/OCR image width that was validated in the earlier sample run.
BOOKS = [
    {
        "id": "latest",
        "title": "最新韩国语语法2",
        "short_title": "最新韩国语语法 2",
        "subtitle": "按语法条目编排的教师用语法参考书",
        "filename": "最新韩国语语法2.pdf",
        "pages": 930,
        "printed_offset": 24,
        "width": 1300,
        "accent": "#2c6e57",
        "tint": "#e8f1ec",
    },
    {
        "id": "baifeng",
        "title": "白峰子韩国语语法词典",
        "short_title": "白峰子语法词典",
        "subtitle": "以词尾、惯用型为单位检索的语法词典",
        "filename": "白峰子韩国语语法词典.pdf",
        "pages": 621,
        "printed_offset": 15,
        "width": 1500,
        "accent": "#a4562b",
        "tint": "#faeee5",
    },
    {
        "id": "guoyu",
        "title": "国语文法",
        "short_title": "国语文法",
        "subtitle": "韩国国语语法体系：篇、章、节层层展开",
        "filename": "国语文法.pdf",
        "pages": 1517,
        "printed_offset": 4,
        "width": 1400,
        "accent": "#315b8a",
        "tint": "#e9f0f8",
    },
]
BOOK_BY_ID = {b["id"]: b for b in BOOKS}


def norm_text(text: str) -> str:
    """Normalize for substring matching across punctuation/spacing differences.

    Hangul syllables, Han characters, Latin letters and digits are kept; spaces,
    hyphens, middle dots, parentheses and other punctuation are dropped.
    """
    text = unicodedata.normalize("NFKC", text or "").lower()
    return "".join(ch for ch in text if ch.isalnum())


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH), timeout=60)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout=60000")
    return con


def init_db() -> sqlite3.Connection:
    con = connect()
    # journal_mode is persistent for the database file. Only switch a fresh
    # database; issuing PRAGMA journal_mode=WAL on every connection makes
    # readers wait for a write lock while indexer workers are committing.
    mode = con.execute("PRAGMA journal_mode").fetchone()[0]
    if str(mode).lower() != "wal":
        con.execute("PRAGMA journal_mode=WAL")
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS books (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            pages INTEGER NOT NULL,
            indexed_pages INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS pages (
            book_id TEXT NOT NULL,
            page_no INTEGER NOT NULL,
            printed INTEGER,
            image TEXT NOT NULL,
            width INTEGER,
            height INTEGER,
            status TEXT NOT NULL DEFAULT 'pending',
            error TEXT,
            ocr_sec REAL,
            line_count INTEGER DEFAULT 0,
            char_count INTEGER DEFAULT 0,
            norm_text TEXT,
            tries INTEGER NOT NULL DEFAULT 0,
            indexed_at TEXT,
            PRIMARY KEY (book_id, page_no)
        );
        CREATE INDEX IF NOT EXISTS idx_pages_status ON pages(status);
        CREATE TABLE IF NOT EXISTS lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL,
            page_no INTEGER NOT NULL,
            line_no INTEGER NOT NULL,
            txt TEXT NOT NULL,
            norm TEXT NOT NULL,
            x1 REAL, y1 REAL, x2 REAL, y2 REAL
        );
        CREATE INDEX IF NOT EXISTS idx_lines_page ON lines(book_id, page_no);
        CREATE TABLE IF NOT EXISTS toc (
            book_id TEXT NOT NULL,
            ord INTEGER NOT NULL,
            level INTEGER NOT NULL,
            title TEXT NOT NULL,
            page_no INTEGER NOT NULL,
            PRIMARY KEY (book_id, ord)
        );
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    # Keep startup read-only when the catalogue is already populated. During
    # bulk indexing three workers commit continuously; an unconditional
    # UPSERT here would needlessly queue the web server behind a write lock.
    existing = {r["id"]: (r["title"], r["pages"])
                for r in con.execute("SELECT id,title,pages FROM books")}
    changed = False
    for b in BOOKS:
        if existing.get(b["id"]) == (b["title"], b["pages"]):
            continue
        con.execute(
            "INSERT INTO books(id,title,pages) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,pages=excluded.pages",
            (b["id"], b["title"], b["pages"]),
        )
        changed = True
    if changed:
        con.commit()
    return con


def image_rel(book_id: str, page_no: int) -> str:
    return f"pages/{book_id}/{page_no:04d}.jpg"


def image_abs(book_id: str, page_no: int) -> Path:
    return PAGES_DIR / book_id / f"{page_no:04d}.jpg"


def printed_page(book_id: str, page_no: int) -> int | None:
    b = BOOK_BY_ID[book_id]
    p = page_no - b["printed_offset"]
    return p if p >= 1 else None
