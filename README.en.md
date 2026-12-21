# Korean Grammar Searcher

[简体中文](README.md) · **English** · [한국어](README.ko.md)

## Overview

**Korean Grammar Searcher** is a local, offline-capable grammar lookup and source-comparison tool for learners and researchers of Korean grammar. It turns scanned Korean grammar books you lawfully possess into a private, searchable local knowledge base: enter a Korean grammar form or a Chinese concept to review matching entries or discussions grouped by book, or jump straight to a page by its printed number. In either case you can open the corresponding original scanned page in one click and check the hit in a translucent highlight box. It can run in your local browser or be packaged as a native-window Windows desktop application, and includes a clean white dictionary-style interface, dedicated grammar-results and page-lookup pages, recent searches, an on-screen Korean keyboard, and a source viewer with zoom, drag, and page navigation.

> **This repository contains sanitized source code only.** It does not include any book PDFs, page scans, OCR text, entry data, translated tables of contents, search databases, model weights, or packaged executables. Full search requires you to supply material you have the right to use and build the index locally.

---

![Clean white dictionary-style home page with the name, search bar, and on-screen Korean keyboard centered on the screen](docs/preview.png)

## Version

- Current version: **v1.2.1** (2026-12-21), simplifying the Korean Grammar page by removing explanatory microcopy and repeated details, and adding Chinese glosses to all 509 chapter-tree nodes.
- The [VERSION](VERSION) file at the repository root is the source of truth for the version number; see [CHANGELOG.md](CHANGELOG.md) for release notes.
- Releases follow Semantic Versioning with annotated Git tags (for example `v1.0.0`); each release updates `VERSION`, `CHANGELOG.md`, the commit message, and the GitHub Release together.

## Features

- **Clean white dictionary-style interface**: a lightweight switch at the top offers **Grammar search**, **Page lookup**, and **Korean Grammar (国语文法)**. The grammar home page keeps only the name, search bar, on-screen Korean keyboard, and recent searches. Its main block is centered both horizontally and vertically in the desktop app, whether the window is restored or maximized.
- **Independent multi-page interaction**: the grammar home, search-results, and page-lookup screens are separate pages; results never expand underneath the home page. Submitting a search opens the results page with **Back to home**, the current query field, and the search button. Returning home reveals recent searches for another click-to-search. Refresh and browser back/forward restore the right page, query, and filter.
- **Guided catalog for Korean Grammar (国语文法)**: the third top-level page keeps only the seal and title, two view tabs, and the directory content, with explanatory microcopy, its search field, and repeated counts, PDF labels, and chapter details removed. The **chapter tree** presents 24 original chapters with 509 curated catalog nodes, each Korean subheading with a Chinese gloss underneath, plus entries for the appendix and back matter. The **grammar-form index** contains the first 90 verified forms explicitly listed by the original. Each compact card shows only the Korean form, Chinese gloss, functional category, and printed page; clicking it opens and highlights the source. Sort by functional category (가나다 within each group) or by Korean 가나다 order. This page is a quick catalog-and-form navigator only; **Grammar search** on the home page still searches all three books together, including Korean or Chinese queries that locate original Guoyu passages and chapters. Both features coexist. Later 1.2.x releases will continue expanding coverage from this usable base.
- **Jump to a printed page**: switch to **Page lookup**, choose a book, then enter its printed page number using the on-screen 0–9 keypad or your keyboard. The placeholder inside the input is vertically centered, disappears while a number is shown, and returns when cleared. Missing-book, empty, non-numeric, and out-of-range inputs each get a clear message stating the selected book, the entered value, and the allowed range. A valid page opens the original-page viewer; readable URL parameters and browser back are supported.
- **On-screen Korean keyboard**: a pure front-end implementation of the standard 두벌식 layout with automatic composition and decomposition of final consonants (받침). `Shift` enters tense consonants and compound vowels; backspace, clear, search, and keyboard collapse are supported. Help and `Shift` status remain visible on mobile too. You can compose words without a Korean input method installed.
- **Whole-module scaling in the desktop app**: only the native desktop window shows `− / +` at the lower right of the Korean keyboard on the grammar home page and at the upper right of the page-lookup form. Both controls share one session scale of 80% / 100% / 120%. Changing it scales the Korean keyboard and the numeric-keypad page together, including keys, text, spacing, and controls; each page's search field and book cards stay stable, and the layout remains centered without horizontal overflow. Nothing changes unless `+ / −` is pressed, and a refresh or restart returns to 100%. Browser tabs and mobile stay at 100% and hide these controls.
- **More breathing room on page lookup**: removed the explanatory sentence under the heading. The title, three book cards, page input, numeric keypad, and jump button now have clearer spacing on desktop, full-screen, and mobile layouts.
- **Three-book comparative search**: two books organized by grammar entries return entry cards for grammar points; the third, a chapter-based academic monograph, is located by source passages and chapters. Results are grouped by book and can be filtered individually.
- **The original page is the only source of truth**: opening an entry or passage loads the original scanned page with zoom, drag, and page navigation; hits are marked with translucent blue boxes. OCR only helps with locating material and does not replace the source.
- **Chinese concepts → Korean terms**: the chapter-based original supports a user-configurable mapping from Chinese concepts to Korean search terms. Without configuration it falls back to ordinary full-text search automatically.
- **Offline desktop edition**: a single-file executable embeds the pages, images, and database it needs. At startup it opens a private HTTP service only on `127.0.0.1` on a random free port and displays it through the system Edge WebView2. No external browser, console window, or telemetry.

## What is in this repository

```text
.
├── app.py                    # Standard-library HTTP server, search, and API
├── common.py                 # Paths, book metadata, SQLite schema/normalization
├── launch.py                 # Local web launcher
├── indexer.py                # PDF → page JPEGs, OCR → SQLite
├── ocr_engine.py             # Chinese + Korean dual-model OCR and line-level fusion
├── desktop_app.py            # Native Windows window + embedded private service
├── static/                   # Vanilla HTML / CSS / JS and derived Korean Grammar catalog data; no build step
├── VERSION                   # Current version number (single source of truth)
├── CHANGELOG.md              # Release history
├── README.en.md              # English README
├── README.ko.md              # Korean README
├── tools/                    # Experimental scripts for layout probing, title re-recognition, entry extraction, etc.
├── packaging/                # Icon/splash generation, PyInstaller build, and runtime hook
├── assets/                   # Original project icon and splash screen
├── examples/                 # Format examples for optional corpus configuration (placeholder text, not book data)
├── requirements.txt          # Full indexing/OCR environment
├── requirements-desktop.txt  # Desktop window and packaging dependencies
├── LICENSE                   # Apache License 2.0
└── NOTICE
```

**Not included — and never to be committed to the public repository:**

- `data/grammar.db`, `data/title_reocr.json`, layout coordinates, entries, tables of contents, term mappings, or any derived OCR;
- scanned images under `data/pages/` and PDFs under `source_books/`;
- `build/`, `dist/`, `*.exe`, logs, browser caches, or personal paths.

These paths are already covered by [.gitignore](.gitignore). Before publishing, you should still run your own sensitive-content scan (see below).

## Requirements

- Python **3.12** (the version verified locally; other newer 3.x versions have not been verified).
- Full indexing: Windows, Linux, and macOS may be tried, with dependencies from `requirements.txt`. GPU acceleration has only been verified on Windows with DirectML.
- Desktop window and packaging: Windows 10/11, WebView2 Runtime (usually included with Windows 11), and dependencies from `requirements-desktop.txt`.
- The front end requires no Node.js, npm, CDN, or web fonts.

## Quick start (with your own data)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

This repository does not ship a searchable three-book database. Build an index from material you have the right to process (next section). The service reads `data/grammar.db` and `data/pages/`; once they are ready:

```powershell
python app.py
# Open http://127.0.0.1:8765/ in your browser
```

Or double-click `start_search.cmd` / run `python launch.py`. The launcher prefers the project’s own `.venv`, otherwise the `python` on PATH, and does not depend on paths from any particular computer.

## Build an index from your own material

1. **Add source files**: put the PDFs in `source_books/`, or point `GRAMMAR_SRC_DIR` at your directory. Default metadata lives in `BOOKS` in [common.py](common.py) (title, page count, source filename, scan width, printed-page offset). For other books, update it together with the book display information in the front-end `static/app.js`.
2. **Initialize and render pages**:

   ```powershell
   python indexer.py init
   python indexer.py render
   python indexer.py status
   ```

   `render` generates the site’s JPEGs from the scan images embedded in the PDF. `tools/normalize_guoyu_pages.py` in this repository is an idempotent maintenance script for one negative-scan source book; if your own books also need inversion, first check their scan style and adapt the paths, page ranges, and thresholds in that script, or simply skip it.

3. **OCR (resumable)**:

   ```powershell
   python indexer.py ocr --workers 2 --retry-failed
   ```

   The first RapidOCR run may need to download its own open-source model weights; the model cache is managed by RapidOCR and is not stored in this repository. CPU works but is slower. To use DirectML:

   ```powershell
   pip install --no-deps --target .runtime\dml onnxruntime-directml==1.24.4
   ```

   `ocr_engine.py` prefers `.runtime/dml`; set `GRAMMAR_OCR_DML=0` to force CPU. If you want to use a different CPU ONNX Runtime, do not install it into the same environment as the DML version — keep the installations isolated as above.

4. **Entry-level indexing (optional, requires adaptation)**: `tools/probe_bands.py`, `tools/reocr_titles.py`, and `tools/extract_entries.py` are reference tools for extracting entry titles, definitions, and body lines from scanned layouts. They depend on thresholds, title coordinates, and intermediate JSON tuned for specific layouts and are not general-purpose PDF parsers; different books or layouts will usually require retuning. The docstring of `normalize_guoyu_pages.py` describes what it operates on.

### Optional local corpus configuration (not distributed with the repository)

Place the following files under the local `data/` directory to tailor the site to the specific books you own. Without them the application still starts; chapter navigation, concept mappings, and manual entry-title corrections are simply empty:

| File | Purpose | Example format |
|---|---|---|
| `data/guoyu_toc.json` | Table of contents for the chapter-based original: `[chapter number, original title, Chinese display title, starting printed page]` | [examples/guoyu_toc.example.json](examples/guoyu_toc.example.json) |
| `data/guoyu_back.json` | Appendix / references / index: `[original name, Chinese name, printed page]` | [examples/guoyu_back.example.json](examples/guoyu_back.example.json) |
| `data/guoyu_terms.json` | `[Chinese query aliases[], original-book search terms[], chapter number or -1]` | [examples/guoyu_terms.example.json](examples/guoyu_terms.example.json) |
| `data/title_overrides.json` | Local manual corrections for individual misread OCR titles | [examples/title_overrides.example.json](examples/title_overrides.example.json) |

When the offline desktop build script runs, the first three corpus profiles present under the local `data/` directory are bundled into the generated EXE so three-book search (including Chinese concept lookup in *Korean Grammar*) works in the desktop app. These private files are never copied into the public repository.

**Do not paste real book tables of contents, definitions, examples, translations, or large OCR passages into public issues, examples, or commits.**

## Configuration

| Environment variable | Default | Description |
|---|---|---|
| `GRAMMAR_HOST` | `127.0.0.1` | Local HTTP bind address; exposing it to the public internet is not recommended |
| `GRAMMAR_PORT` | `8765` | Web-edition port; ignored by the desktop edition, which chooses a free port |
| `GRAMMAR_DATA_DIR` | `<repo>/data` | Directory for SQLite, page images, and caches |
| `GRAMMAR_SRC_DIR` | `<repo>/source_books` | Directory containing source PDFs |
| `GRAMMAR_OCR_DML` | `1` | Use the GPU when a DirectML runtime is available; set `0` to force CPU |
| `GRAMMAR_ORT_DML_DIR` | `<repo>/.runtime/dml` | Isolated installation directory for ONNX Runtime DirectML |
| `GRAMMAR_DESKTOP_HOME` | `%LOCALAPPDATA%\KoreanGrammarSearch` | Directory for desktop logs and WebView profile / recent-search storage |

## Package as a Windows desktop executable

Finish indexing first and make sure `data/grammar.db` and `data/pages/` exist, then install the desktop packaging dependencies:

```powershell
pip install -r requirements-desktop.txt
python packaging\build_desktop.py
```

- Output: `build/dist/韩语语法检索器.exe` (single file; its size is determined mainly by your own scans and database — the source repository contains no built artifact).
- `--install` copies the build result to the current user’s Desktop; `--skip-assets` reuses existing icon assets.
- The build script first creates a consistent read-only snapshot through the SQLite backup API, then packages with PyInstaller onefile + windowed + splash. It contains integrity checks for this three-book corpus (3,068 pages); update them if you reuse it with another corpus.
- The window defaults to 1320×900, allows maximizing and resizing, and has a minimum size of 400×620; closing the window exits the process and stops the private service. The splash screen is original artwork, as is the project icon.
- `packaging/pyi_rth_pythonnet.py` helps frozen pythonnet locate `Python.Runtime.dll` and the bundled Python DLL — one of the most fragile parts of Windows one-file packaging. If you upgrade `pywebview`, `pythonnet`, or `PyInstaller`, test double-click launch again in a clean virtual machine.
- Troubleshooting log: `%LOCALAPPDATA%\KoreanGrammarSearch\logs\desktop.log`. Desktop recent searches are stored in the WebView profile in the same directory, not in the installation directory.

## How it works and its boundaries

- **Search**: text is normalized with NFKC and lower-casing, and punctuation and whitespace are removed; parentheses marking optional grammar are expanded into with/without variants. Entry lookup prioritizes adjacent whole phrases and complete title matches, then uses definitions and body lines as support. Source-page search locates lines and passages.
- **Results page**: a separate screen with the mode switch on top and its own action bar — Back to home, the current query field, and Search. Results appear as white cards with soft shadows. On desktop, entry results and concept results sit side by side or in columns; mobile switches to a single-column responsive layout.
- **Page lookup**: converts the printed page to the corresponding PDF page using each book’s offset, then opens the same viewer. Validation states name the selected book, the entered value, and its searchable range, and never open a blank page.
- **Viewer**: hit regions are drawn using original book image coordinates; zoomed pages can be scrolled or dragged. The viewer never modifies the scanned image. Desktop mode hides the external “raw image in a new tab” link.
- **Accuracy**: OCR of small print, superscripts/subscripts, tables, and multi-column tables of contents can contain errors. Hits are only pointers; trust the original scanned page. This project does not guarantee verbatim OCR accuracy and does not treat recognized text as an authoritative transcription.
- **Privacy**: the web edition listens only on the local loopback address; the front end requests only same-origin `/api/*`, `/pages/*`, and `/static/*`. The desktop edition’s random loopback port is used only by the embedded WebView. There is no account system, third-party analytics, or cloud sync. Before publishing the public repository, still check the commits yourself so that private paths, book annotations, caches, or keys do not enter Git history.

## Suggested verification

```powershell
python -m compileall app.py common.py indexer.py ocr_engine.py desktop_app.py tools packaging
python -c "import app, common, indexer, ocr_engine, desktop_app; print('imports ok')"
git status --short --ignored
```

In a fresh clone with no real corpus, you can start the service and test the home page, keyboard component, and empty-data API responses. End-to-end search, scan-page viewing, and verification of the packaged desktop app must be done locally with material you lawfully hold. Do not commit book-page screenshots or databases to the repository for testing.

## License

Copyright 2026 Nerula.

Original code and original graphic assets in this project are licensed under the **Apache License 2.0**, see [LICENSE](LICENSE) and [NOTICE](NOTICE). Third-party Python packages, models, and system components belong to their respective authors under their own licenses; this repository does not include their model weights or any book content.
