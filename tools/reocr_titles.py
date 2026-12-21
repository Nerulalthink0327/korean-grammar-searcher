"""Re-read just the grammar title boxes with the Korean + Chinese recognizers.

Full-page OCR is optimized for the running text.  White-on-tinted headings
lose their spacing there, so the narrow title crop is recognized separately
and cached in data/title_reocr.json.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ocr_engine import make_engines, run_engine

OUT = ROOT / "data" / "title_reocr.json"


def boxes_for(book: str) -> list[dict]:
    if book == "baifeng":
        arr = json.loads((ROOT / "data" / "baifeng_boxes.json").read_text())
        return [x for x in arr if 85 <= x["page"] <= 608 and x["bw"] < 1300]
    raw = json.loads((ROOT / "data" / "header_bands_raw.json").read_text())["latest"]
    return [x for x in raw if x["r"] < 95 and x["maxw"] >= 900 and x["bh"] >= 100 and x["page"] >= 25]


def key_of(x: dict) -> str:
    return f"{x['page']}:{x['y1']}:{x['y2']}"


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "baifeng"
    cache = json.loads(OUT.read_text()) if OUT.exists() else {}
    book_cache = cache.setdefault(which, {})
    boxes = boxes_for(which)
    zh, ko, _ = make_engines()
    t0 = time.time()
    pending = [x for x in boxes if which not in cache or key_of(x) not in book_cache]
    print(f"{which}: {len(boxes)} boxes, {len(pending)} to do", flush=True)
    for n, x in enumerate(pending, 1):
        im = Image.open(ROOT / "data" / "pages" / which / f"{x['page']:04d}.jpg").convert("RGB")
        crop = im.crop((max(0, x["x1"] - 4), max(0, x["y1"] - 3), min(im.width, x["x2"] + 5), min(im.height, x["y2"] + 5)))
        crop = crop.resize((int(crop.width * 1.3), int(crop.height * 1.3)), Image.Resampling.LANCZOS)
        arr = np.asarray(crop)
        kz = run_engine(ko, arr)
        zz = run_engine(zh, arr) if which == "baifeng" else []
        book_cache[key_of(x)] = {
            "ko": [{"t": r["txt"], "s": round(r["score"], 3)} for r in kz],
            "zh": [{"t": r["txt"], "s": round(r["score"], 3)} for r in zz],
        }
        if n % 10 == 0 or n == len(pending):
            OUT.write_text(json.dumps(cache, ensure_ascii=False))
            print(f"  {n}/{len(pending)} in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
