"""Turn the negative (white-on-black) scans of 《国语文法》 into readable paper.

The supplied PDF renders most pages of this book as photographic negatives.
OCR already copes with them, but black thumbnails are hard to browse.  This
one-off, idempotent maintenance script inverts only dark scanned pages 4-1516
in the derived `data/pages/guoyu` cache.  Geometry is unchanged, so OCR text,
line boxes, entry boxes and page anchors all stay valid.  The source PDFs are
never modified.  Pages 1-3 and 1517 are already light and are left alone.
Page 4 is a mixed press-quote page (white paper margin + a negative halftone);
only its dark right-hand region is inverted, keeping the margin warm/white.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageOps


def brightness(im: Image.Image) -> float:
    g = im.convert("L")
    g.thumbnail((96, 96))
    h = g.histogram()
    return sum(i * n for i, n in enumerate(h)) / (g.width * g.height)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write the inverted JPEGs (otherwise dry-run)")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    folder = root / "data" / "pages" / "guoyu"
    chosen: list[tuple[int, float]] = []
    for page in range(5, 1517):
        path = folder / f"{page:04d}.jpg"
        with Image.open(path) as im:
            level = brightness(im)
        if level < 70:  # negative scan (the blank ones are almost pure black)
            chosen.append((page, level))
    print(f"negative pages selected: {len(chosen)} / 1512")
    # Mixed page 4: detect the dark rectangle's left edge on the original.
    p4 = folder / "0004.jpg"
    with Image.open(p4) as src:
        mixed = src.convert("RGB")
    gray = mixed.convert("L")
    cols = gray.resize((mixed.width, 1)).tobytes()
    # A column is dark when the average of its pixels is below mid-grey.
    left = next((x for x, v in enumerate(cols) if v < 128), None)
    mixed_needs_work = left is not None and brightness(mixed.crop((left, 0, mixed.width, mixed.height))) < 70
    print(f"mixed page 4: {'negative right-hand panel' if mixed_needs_work else 'already normal'} (x={left})")
    if not args.apply:
        print("dry-run; pass --apply to write")
        return 0
    if mixed_needs_work and left is not None:
        mixed.paste(ImageOps.invert(mixed.crop((left, 0, mixed.width, mixed.height))), (left, 0))
        mixed.save(p4, "JPEG", quality=92, optimize=True, progressive=True)
        print("inverted page 4 press-quote panel", flush=True)
    done = 0
    for page, _ in chosen:
        path = folder / f"{page:04d}.jpg"
        # Read fully before replacing the same file.
        with Image.open(path) as src:
            normal = ImageOps.invert(src.convert("RGB"))
            before = path.stat().st_size
        normal.save(path, "JPEG", quality=92, optimize=True, progressive=True)
        after = path.stat().st_size
        done += 1
        if done % 100 == 0 or done == len(chosen):
            print(f"inverted {done}/{len(chosen)} (last p{page}: {before//1024}→{after//1024} KiB)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
