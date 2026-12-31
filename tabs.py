from destinations import order
import base64,io,re
from PIL import Image
import numpy as np

def pages(d):
    batch=d.get('batch','').strip()
    names=[s.strip() for s in re.split('[,，、]',batch)] if batch else list(dict.fromkeys(s['tab'] for s in d['steps']))
    allnames=[('（不取用通貨）' if d['steps'] and all(s.get('special') in ('移動物品','鑄匠台') for s in d['steps']) else d['bank'].strip())]+names
    if any(not s for s in allnames) or len(set(allnames))!=len(allnames):raise ValueError('通貨與目標頁須有不同且非空的名稱')
    return allnames
def expand(d):
    tabs=pages(d)[1:]
    if not d['batch'].strip():return d['steps']
    return [dict(s,tab=name,step_number=i) for i,s in enumerate(d['steps'],1) for name in tabs]

def preview_search(io, catalog, selected, regex):
    if io.g[1:] != [0,0,1920,1080]:
        raise ValueError('請在主螢幕以 1920×1080 開啟遊戲')
    if not selected:
        raise ValueError('請先勾選目標倉庫')
    name=selected[0]
    matches=[p for p in catalog['pages']['倉庫'] if p['name']==name]
    if len(matches)!=1 or matches[0]['type'] not in ('大倉','小倉') or not matches[0].get('active'):
        raise ValueError('請重新校準目標倉庫 '+name)
    io.d={'search_only':True,'shared':dict(catalog,delay=max(1000,catalog.get('delay',420))), 'lookup':{name:matches[0]}}
    io.switch(name)
    io.verify(name)
    io.search(regex)
    io.verify(name)

def pack(image):
    b=io.BytesIO();image.save(b,'PNG');return base64.b64encode(b.getvalue()).decode()
def unpack(s):return Image.open(io.BytesIO(base64.b64decode(s))).convert('RGB')
def find(strip,pair,active=False):
    arr=np.array(strip.convert('RGB'),dtype=np.float32)
    imgs=[np.array(unpack(s),dtype=np.float32) for s in pair]
    h,w,_=imgs[0].shape
    if arr.shape[0]!=h or arr.shape[1]<w:raise ValueError('頁籤列尺寸已變')
    windows=np.lib.stride_tricks.sliding_window_view(arr,w,axis=1).transpose(1,0,3,2)
    def error(img):
        return np.sqrt(np.mean((windows-img)**2,axis=(1,2,3)))
    on,off=map(error,imgs)
    scores=np.minimum(on,off);x=int(scores.argmin())
    if scores[x]>13:raise ValueError('無法辨識頁名')
    if any(scores[j]<max(14,scores[x]+4) for j in range(len(scores)) if abs(j-x)>w//2):raise ValueError('頁名圖樣不唯一')
    if active and on[x]+2>=off[x]:raise ValueError('未確認頁籤已選取')
    return x+w//2
def locate(im,templates,active=None):
    result={}
    for name,pair in templates.items():
        try:x=find(im,pair,name==active)
        except ValueError as e:raise ValueError(name+'：'+str(e))
        if any(abs(x-v)<12 for v in result.values()):raise ValueError('分頁辨識重疊')
        result[name]=x
    return result
def summary(d):
    total={}
    for s in expand(d):
        cur=(s['special']+' → '+' → '.join(order(s['dest']))+' 原料') if s.get('special') in ('移動物品','鑄匠台') else s['currency'];total[cur]=total.get(cur,0)+s['cap'] if s['cap'] and total.get(cur)!= '無上限' else '無上限'
    return '通貨頁：'+pages(d)[0]+'\n目標：'+' → '.join(pages(d)[1:])+'\n整批消耗上限\n'+'\n'.join(f'{k} × {v}' for k,v in total.items())
