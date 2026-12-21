from PIL import Image
import numpy as np, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def scan_latest(p):
    im=Image.open(ROOT/'data/pages/latest'/f'{p:04d}.jpg').convert('RGB'); a=np.array(im).astype(np.int16); r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]; W=a.shape[1]
    m=(g-r>12)&(g-b>4)&(g<225)&(r<200); rows=m.sum(axis=1); bands=[]; on=False
    for y,v in enumerate(rows):
        strong=v>0.25*W
        if strong and not on: s=y; on=True
        if on and (not strong or y==len(rows)-1):
            if y-s>=30:
                seg=m[s:y]; xs=np.where(seg.any(axis=0))[0]; fill=rows[s:y].mean()/max(1,(xs[-1]-xs[0]+1)); pix=a[s:y][seg]
                bands.append(dict(page=p,y1=int(s),y2=int(y-1),maxw=int(rows[s:y].max()),x1=int(xs[0]),x2=int(xs[-1]),fill=round(float(fill),2),r=round(float(pix[:,0].mean()),1),g=round(float(pix[:,1].mean()),1),bh=int(y-s),bw=int(xs[-1]-xs[0]+1)))
            on=False
    return bands

def scan_baifeng(p):
    im=Image.open(ROOT/'data/pages/baifeng'/f'{p:04d}.jpg').convert('L'); a=np.array(im); H,W=a.shape
    m=a<226; rows=m.sum(axis=1); bands=[]; on=False
    for y,v in enumerate(rows):
        strong=v>0.55*W
        if strong and not on: s=y; on=True
        if on and (not strong or y==len(rows)-1):
            if y-s>=12:
                seg=m[s:y]; xs=np.where(seg.any(axis=0))[0]; fill=rows[s:y].mean()/max(1,(xs[-1]-xs[0]+1)); vals=a[s:y][seg]
                bands.append(dict(page=p,y1=int(s),y2=int(y-1),maxw=int(rows[s:y].max()),x1=int(xs[0]),x2=int(xs[-1]),fill=round(float(fill),2),mean=round(float(vals.mean()),1),bh=int(y-s),bw=int(xs[-1]-xs[0]+1)))
            on=False
    return bands

if __name__=='__main__':
    t=time.time(); res={}
    for bid,scan,n in [('latest',scan_latest,930),('baifeng',scan_baifeng,621)]:
        with ThreadPoolExecutor(max_workers=8) as ex: out=list(ex.map(scan,range(1,n+1)))
        bands=[b for arr in out for b in arr]; res[bid]=bands
        print(bid,'bands',len(bands),'pages with bands',len(set(b['page'] for b in bands)),'time',round(time.time()-t,1))
    (ROOT/'data/header_bands_raw.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf-8')
