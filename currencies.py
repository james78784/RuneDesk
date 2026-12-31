"""Display order for the 34 confirmed fixed currency slots."""
PRIORITY = ('知識卷軸','蛻變石','增幅石','富豪石','崇高石','點金石','瓦爾寶珠')
OTHER = ('混沌石','神聖石','無效石','機會石','破裂石','低階工匠石','巧匠石',
         '奧術蝕刻師','護甲片','磨刀石','玻璃彈珠','寶石匠的稜鏡')
TIERED = tuple(tier + name for tier in ('高階','完美')
               for name in ('蛻變石','增幅石','富豪石','崇高石','混沌石','工匠石'))
FIXED = PRIORITY + OTHER + TIERED + ('蛻變石碎片','富豪石碎片','機率碎片')

def choices(steps):
    names = [s.get('currency','').strip() for s in steps]
    return list(dict.fromkeys([*FIXED, *(name for name in names if name and name!='煉金石')]))

def slots():
    fixed={}
    for y,name in zip((181,247,315,382,450),('蛻變石','增幅石','富豪石','崇高石','混沌石')):
        for x,prefix in zip((63,123,184),('','高階','完美')):
            fixed[prefix+name]=(x,y)
    for i,name in enumerate(('點金石','瓦爾寶珠','無效石','機會石','破裂石','神聖石')):
        fixed[name]=((266,333,400)[i%3],181 if i<3 else 247)
    for name,xy in zip(('低階工匠石','高階工匠石','完美工匠石','巧匠石','奧術蝕刻師','護甲片','磨刀石','玻璃彈珠','寶石匠的稜鏡','知識卷軸','蛻變石碎片','富豪石碎片','機率碎片'),
                       [(482,181),(542,181),(603,181),(603,247),(470,336),(534,336),(603,336),(534,404),(603,404),(603,490),(299,578),(367,578),(434,578)]):
        fixed[name]=xy
    return fixed

def locate(im):
    import numpy as np
    from pathlib import Path
    if im.size!=(1920,1080):raise ValueError('請在主螢幕使用 1920×1080')
    a=np.asarray(im.convert('L'),dtype=np.float32)
    x,y,ref=np.load(Path(__file__).with_name('currency_edges.npy'),allow_pickle=False).T
    ref=ref.astype(float)-ref.mean()
    ref/=np.sqrt((ref**2).sum())
    def score(dx,dy):
        v=a[y+dy,x+dx]
        v-=v.mean()
        return (ref*v).sum()/max(1.,np.sqrt((v*v).sum()))
    best,dx,dy=max((score(i,j),i,j) for i in range(-10,11) for j in range(-10,11))
    if best<.68:raise ValueError('通貨頁外框不符，請打開通貨頁並移開提示框')
    return {k:[x+dx,y+dy] for k,(x,y) in slots().items()}

def validate(d,bank,im):
    saved=d.get('currency_slots',{}).get(bank)
    if not saved:raise ValueError('請先偵測「'+bank+'」通貨位置')
    live=locate(im)
    if any(k not in saved or max(abs(a-b) for a,b in zip(saved[k],v))>3 for k,v in live.items()):
        raise ValueError('通貨位置已改變，請重新偵測')
    return live

# Inventory capacity, never the currency tab's 5000-item capacity.
def capacity(name):
    if name not in FIXED:raise ValueError('未知的背包堆疊上限：'+name)
    if name=='知識卷軸' or name.endswith('蛻變石'):return 40
    if name.endswith('增幅石'):return 30
    if name in ('機會石','神聖石') or name.endswith('碎片'):return 10
    return 20

def estimate(name,quantity,empty_cells):
    size=capacity(name)
    total=min(quantity,size*empty_cells)
    full,tail=divmod(total,size)
    return [size]*full+([tail] if tail else [])
