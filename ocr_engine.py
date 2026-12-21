"""Dual-script OCR for scanned Chinese/Korean books (RapidOCR, CPU).
Each detected physical line is recognized by a Chinese and a Korean model.
Pure lines take the matching model's text; mixed lines are fused using
per-character boxes (Korean syllables replace garbled Han characters).
"""
import os, re, sys, time
from pathlib import Path
import numpy as np

# Prefer the GPU build of ONNX Runtime (DirectML) when its isolated runtime is
# present. CPU remains the fallback; set GRAMMAR_OCR_DML=0 to force it.
_DML_DIR = os.environ.get(
    "GRAMMAR_ORT_DML_DIR",
    str(Path(__file__).resolve().parent / ".runtime" / "dml"),
)
USE_DML = os.environ.get("GRAMMAR_OCR_DML", "1") != "0" and Path(_DML_DIR).is_dir()
if USE_DML:
    sys.path.insert(0, _DML_DIR)
from rapidocr import RapidOCR
from rapidocr.utils.typings import OCRVersion, LangRec, LangDet, ModelType

HAN = r'[\u4e00-\u9fff\u3400-\u4dbf]'
HANGUL = r'[\uac00-\ud7a3\u1100-\u11ff\u3130-\u318f]'
RE_HAN = re.compile(HAN)
RE_HANGUL = re.compile(HANGUL)
RE_HANGUL_RUN = re.compile(HANGUL + '+')

# punctuation / symbols that are safe to keep from the Chinese model inside Korean spans
PUNCT = set('，。、“”‘’；：？！（）《》〈〉「」『』【】—…·、,.!?;:-()[]{}“”"\'%/&+~*#@_=<>|\\^$`')

def make_engines():
    gpu = {"EngineConfig.onnxruntime.use_dml": True} if USE_DML else {}
    ko = RapidOCR(params={
        **gpu,
        "Global.log_level": "error", "Global.use_cls": False,
        "Det.ocr_version": OCRVersion.PPOCRV5, "Det.lang_type": LangDet.CH, "Det.model_type": ModelType.MOBILE,
        "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.lang_type": LangRec.KOREAN, "Rec.model_type": ModelType.MOBILE,
    })
    zh = RapidOCR(params={**gpu, "Global.log_level": "error"})
    v4 = RapidOCR(params={
        **gpu,
        "Global.log_level": "error", "Global.use_cls": False,
        "Det.ocr_version": OCRVersion.PPOCRV5, "Det.lang_type": LangDet.CH, "Det.model_type": ModelType.MOBILE,
        "Rec.ocr_version": OCRVersion.PPOCRV4, "Rec.lang_type": LangRec.KOREAN, "Rec.model_type": ModelType.MOBILE,
    })
    return zh, ko, v4

def run_engine(eng, img):
    res = eng(img, return_word_box=True, return_single_char_box=True)
    lines = []
    if res is None or not res.txts:
        return lines
    for i, (txt, sc) in enumerate(zip(res.txts, res.scores)):
        pts = res.boxes[i]
        xs = [float(p[0]) for p in pts]; ys = [float(p[1]) for p in pts]
        toks = []
        wr = res.word_results[i] if res.word_results and i < len(res.word_results) else ()
        for item in wr or ():
            try:
                a, b, c = item
                if not isinstance(c, (list, tuple)) or not c:
                    continue
                cx = [float(q[0]) for q in c]; cy = [float(q[1]) for q in c]
                if max(cx) - min(cx) > (max(xs) - min(xs)) * 1.3 + 20:
                    continue
                toks.append({'t': a, 's': float(b), 'x1': min(cx), 'x2': max(cx), 'y1': min(cy), 'y2': max(cy)})
            except Exception:
                continue
        lines.append({'txt': txt, 'score': float(sc), 'x1': min(xs), 'x2': max(xs), 'y1': min(ys), 'y2': max(ys), 'toks': toks})
    return lines

def overlap_ratio(a, b):
    iy = max(0.0, min(a['y2'], b['y2']) - max(a['y1'], b['y1']))
    h = max(1e-6, min(a['y2'] - a['y1'], b['y2'] - b['y1']))
    return iy / h

def group_rows(zh_lines, ko_lines):
    nodes = [('z', i) for i in range(len(zh_lines))] + [('k', i) for i in range(len(ko_lines))]
    parent = list(range(len(nodes)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    for zi in range(len(zh_lines)):
        for ki in range(len(ko_lines)):
            if overlap_ratio(zh_lines[zi], ko_lines[ki]) >= 0.45:
                union(zi, len(zh_lines) + ki)
    rows = {}
    for idx, (kind, i) in enumerate(nodes):
        rows.setdefault(find(idx), {'z': [], 'k': []})[kind].append(i)
    out = []
    for r in rows.values():
        zl = [zh_lines[i] for i in r['z']]; kl = [ko_lines[i] for i in r['k']]
        alll = zl + kl
        y1 = min(l['y1'] for l in alll); y2 = max(l['y2'] for l in alll)
        x1 = min(l['x1'] for l in alll); x2 = max(l['x2'] for l in alll)
        out.append({'z': zl, 'k': kl, 'y1': y1, 'y2': y2, 'x1': x1, 'x2': x2})
    out.sort(key=lambda r: ((r['y1'] + r['y2']) / 2, r['x1']))
    return out

def join_lines(lines):
    if not lines: return ''
    lines = sorted(lines, key=lambda l: l['x1'])
    return ' '.join(l['txt'].strip() for l in lines if l['txt'].strip())

def fuse_row(row, debug=False):
    zl, kl = row['z'], row['k']
    if not zl: return join_lines(kl)
    if not kl: return join_lines(zl)
    zt = join_lines(zl); kt = join_lines(kl)
    zh_han = len(RE_HAN.findall(zt)); ko_h = len(RE_HANGUL.findall(kt))
    if ko_h == 0: return zt
    if zh_han == 0: return kt
    # Korean sentence; Chinese engine only caught an icon/punctuation or a stray glyph
    if zh_han <= 1 and ko_h >= 2:
        return kt
    if ko_h == 1 and zh_han >= 4:
        # isolated single Hangul guess inside a Chinese line: only trust it if a Korean char-box exists
        pass
    ztoks = [t for l in zl for t in l['toks']]
    ktoks = [t for l in kl for t in l['toks']]
    # PP-OCRv4 Korean reads Hangul embedded in Chinese text more completely;
    # use its high-confidence Hangul-syllable boxes, falling back to v5.
    v4toks = [t for l in row.get('v4', []) for t in l['toks']]
    SILL = re.compile('[\uac00-\ud7a3]+')
    kh4 = [t for t in v4toks if SILL.fullmatch(t['t']) and t['s'] >= 0.68]
    kh5 = [t for t in ktoks if RE_HANGUL.search(t['t'])]
    if not kh5 and not kh4:
        return zt if zh_han >= ko_h else kt
    # v5 is primary (better at isolated jamo and spacing); fill its dropped/missed syllables with v4 boxes
    extra = []
    for t in kh4:
        a, b = t['x1'], t['x2']; c = (a + b) / 2; w = max(b - a, 1e-6)
        dup = False
        for p in kh5:
            ov = max(0.0, min(b, p['x2']) - max(a, p['x1']))
            if ov / min(w, max(p['x2'] - p['x1'], 1e-6)) >= 0.25 or p['x1'] <= c <= p['x2']:
                dup = True; break
        if not dup:
            extra.append(t)
    kh = kh5 + extra
    kh.sort(key=lambda t: t['x1'])
    # pitch estimate from Hangul token boxes
    widths = []
    for t in kh:
        n = len(RE_HANGUL.findall(t['t']))
        if n: widths.append((t['x2'] - t['x1']) / n)
    pitch = float(np.median(widths)) if widths else 24.0
    margin = max(8.0, 0.95 * pitch)
    # cluster adjacent Hangul tokens into spans
    spans = []
    for t in kh:
        a, b = t['x1'], t['x2']
        if spans and a - spans[-1][1] <= 0.75 * pitch:
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    regions = [((a + b) / 2 - (b - a) / 2 - margin, (a + b) / 2 + (b - a) / 2 + margin) for a, b in spans]
    kept = []
    for t in ztoks:
        txt = t['t']
        if any(ch in PUNCT or ch.isspace() or ch.isdigit() for ch in txt) and not RE_HAN.search(txt) and not RE_HANGUL.search(txt):
            kept.append((t, txt))
            continue
        if RE_HAN.search(txt) or RE_HANGUL.search(txt):
            c = (t['x1'] + t['x2']) / 2; a, b = t['x1'], t['x2']; w = max(b - a, 1e-6)
            covered = False
            for ra, rb in regions:
                ov = max(0.0, min(b, rb) - max(a, ra))
                if ov / w >= 0.3 or ra <= c <= rb:
                    covered = True; break
            if covered:
                continue
        kept.append((t, txt))
    # add Korean syllables only (punctuation is kept from the Chinese model to avoid duplicates)
    for t in kh:
        h = ''.join(RE_HANGUL_RUN.findall(t['t']))
        if h:
            kept.append((t, h))
    kept.sort(key=lambda p: ((p[0]['x1'] + p[0]['x2']) / 2, p[0]['x1']))
    out = ''.join(txt for _, txt in kept)
    out = re.sub(r'[ \t]+', ' ', out).strip()
    if debug:
        return {'text': out, 'zh': zt, 'ko': kt, 'regions': regions, 'pitch': pitch}
    return out

def ocr_image_bytes(zh, ko, v4, png_bytes, debug=False, with_boxes=False):
    """Recognize one page image.

    Returns (text, stats) normally. With with_boxes=True returns
    (lines, stats), where each line is {txt, x1, y1, x2, y2} in pixels of the
    supplied image. Keeping boxes lets the website highlight hits and crop the
    original scan around them.
    """
    t0 = time.time()
    zh_lines = run_engine(zh, png_bytes)
    ko_lines = run_engine(ko, png_bytes)
    rows = group_rows(zh_lines, ko_lines)
    need_v4 = True
    v4_lines = run_engine(v4, png_bytes) if need_v4 else []
    for r in rows:
        r['v4'] = []
    for l in v4_lines:
        best = None; bs = 0.0
        for r in rows:
            ov = overlap_ratio(r, l)
            if ov > bs: bs = ov; best = r
        if best is not None and bs >= 0.45:
            best['v4'].append(l)
    out = []
    boxed = []
    for r in rows:
        if debug:
            out.append({'y1': r['y1'], 'y2': r['y2'], 'zh': join_lines(r['z']), 'ko': join_lines(r['k']), 'fused': fuse_row(r, debug=True)})
        else:
            txt = fuse_row(r)
            if txt.strip():
                out.append(txt)
                boxed.append({'txt': txt, 'x1': round(r['x1'], 1), 'y1': round(r['y1'], 1),
                              'x2': round(r['x2'], 1), 'y2': round(r['y2'], 1)})
    stats = {'sec': round(time.time() - t0, 2), 'zh_lines': len(zh_lines),
             'ko_lines': len(ko_lines), 'rows': len(out)}
    if debug:
        return out
    if with_boxes:
        return boxed, stats
    return '\n'.join(out), stats
