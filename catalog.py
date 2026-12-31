import icons
import geometry
import json,time,pathlib,re
from PIL import ImageGrab,Image,ImageDraw
import numpy as np
from tabs import pack,unpack
file=pathlib.Path(__file__).with_name('catalog.json')
sizes={'背包':(12,5),'商店':(12,12),'小倉':(12,12),'大倉':(24,24)}
def defaults():
    return dict(box={'背包':[1298,617,1877,827],'商店':[43,188,621,766],'小倉':[43,152,621,730],'大倉':[30,139,634,743],'商店清單':[704,127,822,150.7],'倉庫清單':[708,93,808,116.64],'倉庫頁籤列':[16,94,650,125],'頁籤列':[16,128,650,160]},pages={'商店':[],'倉庫':[]},threshold=23,delay=420)
def load():
    if not file.exists():return defaults()
    d=json.loads(file.read_text(encoding='utf8'))
    if '倉庫頁籤列' not in d['box']:
        d['box']['倉庫頁籤列']=defaults()['box']['倉庫頁籤列']
        d['box']['倉庫清單']=defaults()['box']['倉庫清單']
        d['pages']['倉庫']=[]
    return d
def save(d):
    tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');tmp.replace(file)
def coords(d,k):
    x,y,X,Y=d['box'][k];n,m=sizes[k]
    dx=(X-x)/(n-1);dy=(Y-y)/(m-1)
    if min(dx,dy)<10 or abs(dx-dy)>max(dx,dy)*.12:raise ValueError('請重新設定 '+k+' 首末格中心')
    return [(i+1,j+1,(round(x+i*dx),round(y+j*dy))) for i in range(n) for j in range(m)]
def occupied(im,d,k='商店',allcells=False,preview=None):
    jobs=coords(d,k);r=round((jobs[1][2][1]-jobs[0][2][1])*.37)
    a=np.asarray(im.convert('RGB'));out=[]
    for i,j,(x,y) in jobs:
        if not (r<=x<im.width-r and r<=y<im.height-r):raise ValueError('座標超出螢幕')
        tile=a[y-r:y+r,x-r:x+r].max(axis=2)
        if allcells or np.percentile(tile,95)>=d['threshold']:
            out.append((i,j,(x,y)))
    if preview:
        screen=im.copy();draw=ImageDraw.Draw(screen)
        for idx,(_,_,(x,y)) in enumerate(out,1):
            draw.rectangle((x-r,y-r,x+r,y+r),outline='cyan',width=2)
            draw.text((x-r+2,y-r+2),str(idx),fill='yellow',stroke_width=1,stroke_fill='black')
        x,y,X,Y=d['box'][k];screen.crop((x-r-5,y-r-5,X+r+5,Y+r+5)).save(preview)
    return out
def rowbox(d,kind,i):
    x,y,X,Y=d['box'][kind+'清單'];h=Y-y
    if X-x<35 or not 12<=h<=70:raise ValueError('請標記清單第一行文字區的外框')
    return x,round(y+h*i),X,round(y+h*(i+1))-1
def detect(im,d,kind,limit=0):
    from rapidocr_onnxruntime import RapidOCR
    count,_=geometry.measure(im,kind,d)
    if limit and count!=limit:raise ValueError('分頁數不符')
    ocr=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1)
    out=[]
    for i in range(count):
        x,y,X,Y=rowbox(d,kind,i)
        crop=im.crop((x,y,X,Y)).convert('RGB')
        arr=np.array(crop)
        mask=np.flatnonzero(arr[3:-3,:,0].max(0)>162)
        view=crop
        if np.median(arr[3:-3,:,0])>158 and np.median(arr[3:-3,:,2])>145:
            view=Image.fromarray(np.clip((180-arr[:,:,2].astype(float))*3,0,255).astype('uint8')).convert('RGB')
        elif len(mask) and mask[-1]+12<crop.width:
            view=crop.crop((0,0,int(mask[-1])+10,crop.height))
        z=view.resize((view.width*3,view.height*3))
        res=ocr(np.array(z)[:,:,::-1].copy(),use_det=False,use_cls=False)[0]
        name,score=res[0] if res else ('',0)
        name=re.sub(r'^(Magic|Rare|Normal)Base$',r'\1 Base',name.strip())
        if score<.45:name=''
        typ=kind if kind=='商店' else icons.classify(im,x,(y+Y)//2)
        out.append(dict(marker=True,active=True,name=name or f'待命名{i+1}',score=float(score),img=pack(crop),idx=i,type=typ,kind=kind,pos=[(x+X)//2,(y+Y)//2]))
    if not out:raise ValueError('找不到頁名，請展開並固定右側清單')
    from collections import Counter
    for page in out:
        if not page['name'].startswith('待命名'):continue
        votes=Counter(other['name'] for other in out if other['score']>.70 and matchrow(unpack(page['img']),other))
        if len(votes)==1 and max(votes.values())>=2:
            page['name']=next(iter(votes));page['matched']=True
    counts=Counter(p['name'] for p in out);seen=Counter()
    for p in out:
        n=p['name'];seen[n]+=1
        if counts[n]>1:p['name']=f'{n} #{seen[n]}'
    return out
def classify(im,d):
    a=np.asarray(im.convert('L'),float)
    def strength(k):
        x,y,X,Y=d['box'][k];n=sizes[k][0];pitch=(X-x)/(n-1)
        vals=[]
        for axis in [a,a.T]:
            start,end,first=(y,Y,x) if axis is a else (x,X,y)
            for j in range(n-1):
                p=round(first+pitch*(j+.5))
                part=axis[start:end,p-5:p+6]
                if part.shape[1]!=11:continue
                vals.append(np.max(np.median(part[:,3:8],axis=0))-np.median(part[:,[0,10]]))
        return np.median(vals) if vals else 0
    s,b=strength('小倉'),strength('大倉')
    return '大倉' if b>6 and b>=s*.65 else '小倉' if s>6 else '待確認'
def delta(im,encoded):
    a=np.asarray(im.convert('RGB'),float);b=np.asarray(unpack(encoded),float)
    return float(np.sqrt(np.mean((a-b)**2))) if a.shape==b.shape else 999
def matchrow(im,page):
    a=np.asarray(im.convert('L'),float);b=np.asarray(unpack(page['img']).convert('L'),float)
    if a.shape!=b.shape:
        if a.shape[1]!=b.shape[1] or abs(len(a)-len(b))>1:return False
        im=im.resize((b.shape[1],len(b)));a=np.asarray(im.convert('L'),float)
    a-=a.mean(axis=1,keepdims=True);b-=b.mean(axis=1,keepdims=True)
    if np.sum(a*b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6)>.78:return True
    def chroma(img):
        arr=np.asarray(img.convert('RGB'),float)[2:-2]
        diff=arr[:,:,0]-arr[:,:,2]
        return diff-np.median(diff,axis=1,keepdims=True)
    a=chroma(im);b=chroma(unpack(page['img']))
    return np.sum(a*b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6)>.78
def hbox(d,kind):return d['box']['倉庫頁籤列' if kind=='倉庫' else '頁籤列']
def header(d,kind):return ImageGrab.grab(tuple(hbox(d,kind)))
def marker(d,p):
    x,y,X,Y=rowbox(d,p.get('kind','倉庫'),p['idx'])
    return int(np.sum(np.asarray(ImageGrab.grab((x-41,y,x-22,Y)))[:,:,0]>110))>=6
def verify(d,page):
    kind=page.get('kind','商店')
    if page.get('marker'):
        if kind=='倉庫' and page['type'] in ('大倉','小倉','通貨'):
            x,y,X,Y=rowbox(d,kind,page['idx'])
            if icons.classify(ImageGrab.grab(),x,(y+Y)//2)!=page['type']:raise ValueError('倉庫圖示不符，請重新讀取')
        if not marker(d,page) or not matchrow(ImageGrab.grab(rowbox(d,kind,page['idx'])),page):raise ValueError('選中標記或名稱不符 '+page['name'])
        return
    if not page.get('active') or delta(header(d,kind),page['active'])>9:raise ValueError('未核實目前頁籤 '+page['name'])
def switch(d,kind,page,guard,learn=False,search_only=False,slow=False,retried=False):
    import pyautogui as a
    guard();x,y,X,Y=hbox(d,kind)
    a.moveTo(X+5,y-10);time.sleep(.12);guard()
    r=rowbox(d,kind,page['idx'])
    if not matchrow(ImageGrab.grab(r),page):raise ValueError('清單未固定或頁名已變 '+page['name'])
    if kind=='倉庫' and page['type'] in ('大倉','小倉','通貨') and icons.classify(ImageGrab.grab(),r[0],page['pos'][1])!=page['type']:raise ValueError('倉庫圖示不符')
    if kind=='商店' and not learn:
        def select_shop():
            guard()
            a.moveTo(*page['pos'])
            time.sleep(.20)
            guard()
            if tuple(a.position())!=tuple(page['pos']):raise ValueError('商店頁籤游標位置已變動')
            a.click(*page['pos'])
            a.moveTo(X+5,y-10)
        select_shop()
        return wait_shop(d,page,guard,select_shop)
    if slow and kind=='倉庫' and not learn:
        guard();a.moveTo(*page['pos'])
        for _ in range(6):
            time.sleep(.05);guard()
        if tuple(a.position())!=tuple(page['pos']):raise ValueError('切頁前游標位置已變動')
    guard();a.click(*page['pos']);a.moveTo(X+5,y-10)
    if kind=='倉庫' and not learn:
        last='未就緒'
        for attempt in range(5):
            delay=(400 if slow else 250) if attempt else max(1500 if slow else 1000,int(d['delay']))
            while delay>0:
                guard()
                t=min(25,delay);time.sleep(t/1000);delay-=t
            guard()
            try:
                if not matchrow(ImageGrab.grab(r),page):raise ValueError('請展開並固定分頁清單')
                verify(d,page)
                if not search_only and page['type'] in ('小倉','大倉'):
                    detected=geometry.grid(ImageGrab.grab(),kind,d)
                    if detected!=page['type']:
                        raise ValueError(f"預期{page['type']}，格線辨識為{detected}")
                return
            except ValueError as e:last=str(e)
        if slow and not retried and page.get('marker'):
            guard()
            if matchrow(ImageGrab.grab(r),page) and not marker(d,page):
                time.sleep(.25);guard()
                if not marker(d,page):
                    return switch(d,kind,page,guard,search_only=search_only,slow=True,retried=True)
        if retried:raise ValueError(f"{page['name']} 頁補點後仍未確認，已停止，{last}")
        raise ValueError(f"{page['name']} 頁核對 5 次仍失敗，{last}")
    time.sleep(d['delay']/1000);guard()
    if not matchrow(ImageGrab.grab(r),page):raise ValueError('頁名清單消失，請先固定清單')
    if learn:
        page['active']=pack(header(d,kind))
        page['marker']=kind=='倉庫' and marker(d,page)
        detected=geometry.grid(ImageGrab.grab(),kind,d)
        if kind=='倉庫' and page['type']!='通貨':page['type']=detected
        if kind=='商店' and detected!='商店':raise ValueError('無法核對商店格線')
    else:
        verify(d,page)
        if page['type'] in ('小倉','大倉','商店') and geometry.grid(ImageGrab.grab(),kind,d)!=page['type']:
            raise ValueError('分頁種類或格線不符，已停止')
def checkpages(rows):
    if not rows or len({r['name'] for r in rows})!=len(rows):raise ValueError('請檢查空清單或重複頁名')
    if any(not p.get('active') for p in rows):raise ValueError('請先在基礎設定完成逐頁核對與分類')
    for i,p in enumerate(rows):
        if p.get('marker'):continue
        if any(delta(unpack(p['active']),r['active'])<=9 for r in rows[:i]):raise ValueError('頁籤切換無法區別，請檢查頁籤列位置')

def wait_shop(d,page,guard,retry=None):
    for attempt in range(5):
        delay=max(1000,d.get('delay',420)) if not attempt else 250
        while delay>0:
            guard()
            step=min(delay,25)
            time.sleep(step/1000)
            delay-=step
        guard()
        try:
            verify(d,page)
            if geometry.grid(ImageGrab.grab(),'商店',d)!='商店':
                raise ValueError('商店格線未確認')
        except ValueError as err:
            if attempt==4 and retry and page.get('marker'):
                row=rowbox(d,'商店',page['idx'])
                if (matchrow(ImageGrab.grab(row),page) and not marker(d,page)
                        and geometry.grid(ImageGrab.grab(),'商店',d)=='商店'):
                    guard()
                    retry()
                    return wait_shop(d,page,guard)
            if attempt==4:
                raise ValueError(f"第 {page['name']} 頁檢查 5 次仍不符，已停止：{err}") from err
            continue
        guard()
        return
