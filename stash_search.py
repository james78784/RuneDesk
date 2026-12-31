from pathlib import Path
import numpy as np
from PIL import Image

def locate(im):
    if im.size!=(1920,1080):raise ValueError('請使用 1920×1080 主螢幕')
    with Image.open(Path(__file__).with_name('search_anchor.png')) as ref:
        template=np.asarray(ref,dtype=float)
    area=np.asarray(im.crop((396,864,661,927)).convert('L'),dtype=float)
    best=(999,0,0)
    for y in range(25):
        for x in range(25):
            patch=area[y:y+39,x:x+241]
            err=np.abs(patch-template)
            score=max(err[:,213:].mean(),err[:,:5].mean(),err[3:5,5:210].mean(),err[35:37,5:210].mean())
            best=min(best,(score,x,y))
    score,x,y=best
    if score>24:raise ValueError('未找到強調物品搜尋欄，請打開倉庫並移開遮擋')
    return (507+x,884+y)
