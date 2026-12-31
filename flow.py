from pathlib import Path
_size=Path(__file__).with_name("sizes.json")
if not _size.exists():
    try:
        with _size.open("xb") as f:f.write(_size.with_name("sizes_default.json").read_bytes())
    except FileExistsError:pass
import destinations
import special
import hud,navigate
import currencies,supply
import targeting as tg
import shot_cache
import catalog as cat
import tabs
import ctypes as c
c.windll.user32.SetProcessDPIAware()
import os,time,json,queue,threading,subprocess,sys,pathlib
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog,filedialog
import pyautogui as a,pyperclip as cb,psutil,win32gui as w,win32process
from PIL import ImageGrab,ImageDraw
from engine import *
import controls as ctl
a.PAUSE=ctl.ms('pause')
editing=False
previous=set()
base=pathlib.Path(__file__).resolve().parent
os.chdir(base)
file=base/'flow.json'
root=tk.Tk();root.title('RuneDesk Beta v1.0   /   製作工作台');root.geometry(f'{min(1880,root.winfo_screenwidth()-40)}x{min(925,root.winfo_screenheight()-90)}')
hud.start(root)
style=ttk.Style();style.theme_use('clam');style.configure('Treeview',rowheight=28)
import desktop_style
desktop_style.apply(root)
cfg=json.loads(file.read_text(encoding='utf8')) if file.exists() else dict(steps=[],points={},regex=[],opts=['12','12','20','95','400'])
q=queue.Queue();cancel=threading.Event();busy=False;capture=None;child=None
def log(s):
    q.put(str(s))
    if not str(s).startswith('倉庫助手已啟用'):hud.post(s)
def stop(msg):raise RuntimeError(msg)
def held(v):return c.windll.user32.GetAsyncKeyState(v)&32768
def game():
    h=w.GetForegroundWindow()
    if not psutil.Process(win32process.GetWindowThreadProcessId(h)[1]).name().lower().startswith('pathofexile'):stop('請切回 POE2')
    return [h,*w.GetWindowRect(h)]
class IO:
    def __init__(self,d):
        self.g=game();self.d=d;self.p=d['points']
        if self.g[1:]!=d.get('rect'):stop('遊戲視窗位置或大小不同，請重設座標')
        n,m,self.r,self.t,ms=map(int,d['opts'])
        if not (6<=self.r<=100 and 1<=self.t<=255 and 150<=ms<=5000):stop('請檢查取樣半徑、亮度和等待時間')
        self.delay=ms/1000
        self.cells=grid(self.p['首格'],self.p['末格'],n,m)
        self.stock=supply.Supply(self)
        self.index=0
        self.rh=self.r
    def log(self,s):
        log(s)
        with open('run.log','a',encoding='utf8') as f:print(time.strftime('%F %T'),s,file=f)
    def guard(self):
        if cancel.is_set() or ctl.held('stop',held) or game()!=self.g or any(held(i) for i in (1,2,16,17,18)):stop('已中止，請確認游標及通貨')
    def wait(self,n=None):
        if cancel.wait(self.delay if n is None else n):stop('已停止')
        self.guard()
    def move(self,p):
        self.guard();a.moveTo(*p);self.wait(ctl.ms('travel'))
        if list(a.position())!=list(p):stop('滑鼠位置已變動')
    def click(self,p,button='left'):
        self.move(p);a.click(button=button);self.wait()
    def copy(self):
        self.guard();cb.copy('');a.hotkey('ctrl','c');self.wait(ctl.ms('get'));return cb.paste().strip()
    def read(self,p):
        self.move(p);self.wait(ctl.ms('look'));return self.copy()
    def advanced(self,p):
        self.move(p);self.wait(ctl.ms('look'))
        self.guard();cb.copy('')
        a.hotkey('ctrl','alt','c')
        self.wait(ctl.ms('get'))
        return cb.paste().strip()
    def search(self,r):
        from stash_search import locate
        self.move(self.p['停靠點']);self.wait(.15)
        self.click(locate(ImageGrab.grab()))
        self.guard();a.hotkey('ctrl','a');self.wait(.08)
        if not r:a.press('backspace');self.wait(.15)
        if r:
            cb.copy(r)
            if cb.paste()!=r:stop('剪貼簿內容不符')
            self.guard();a.hotkey('ctrl','v');self.wait(max(.18,ctl.ms('paste')))
            a.hotkey('ctrl','a');self.wait(.08)
            if self.copy()!=r:stop('無法核對搜尋框文字')
        # Release the edit selection before asking the game to copy an item.
        self.click((332,70))
        self.move(self.p['停靠點']);self.wait()
    def strip(self):
        self.guard()
        x,y=self.p['頁籤列左上'];X,Y=self.p['頁籤列右下']
        if not (16<=Y-y<=100 and 40<=X-x<=3000):stop('請正確標記頁籤列範圍')
        return ImageGrab.grab((x,y,X,Y),all_screens=True).convert('RGB')
    def learn(self):
        names=tabs.pages(self.d)
        x,y=self.p['頁籤列左上'];im=self.strip()
        centers={n:self.p['頁名/'+n][0]-x for n in names}
        if any(not (10<=v<=im.width-10 and y<=self.p['頁名/'+n][1]<y+im.height) for n,v in centers.items()):stop('頁名中心必須在頁籤列內')
        if any(abs(v-u)<20 for n,v in centers.items() for m,u in centers.items() if n!=m):stop('標記過近或重複')
        shots={}
        for n in names:
            self.click(self.p['頁名/'+n]);self.move(self.p['停靠點']);self.wait()
            shots[n]=self.strip()
        result={}
        for i,n in enumerate(names):
            pos=centers[n];half=min(pos,im.width-pos,12+max(0,len(n)-1)*6,min(abs(pos-u)//2 for m,u in centers.items() if m!=n))
            box=(pos-half,0,pos+half,im.height)
            result[n]=[tabs.pack(shots[m].crop(box)) for m in (n,names[i-1])]
        for n,shot in shots.items():
            found=tabs.locate(shot,result,n)
            if any(abs(found[k]-centers[k])>3 for k in names):stop('頁名對照失敗')
        self.guard()
        for i,n in enumerate(names,1):tabs.unpack(result[n][0]).save(shot_cache.shot('tab',i))
        q.put(('learned',result))
    def verify(self,name=None):
        if self.d.get('shared'):
            if name is None:return
            page=self.d['lookup'][name]
            for attempt in range(5):
                self.guard()
                try:
                    cat.verify(self.d['shared'],page)
                except ValueError as err:
                    if attempt==4:
                        raise RuntimeError(f'{name} 頁連續 5 次核對失敗，未重點物品 ｜ {err}') from err
                    if not attempt:
                        self.log(f'{name} 頁核對暫時失敗，移開游標後重試 ｜ {err}')
                        self.move(self.p['停靠點'])
                    self.wait(.25)
                else:
                    if attempt:self.log(f'{name} 頁第 {attempt+1} 次核對成功，繼續流程')
                    break
            return
        model={n:self.d['models'][n] for n in tabs.pages(self.d)}
        x,y=self.p['頁籤列左上']
        im=self.strip();found=tabs.locate(im,model,name)
        return {k:(x+v,y+im.height//2) for k,v in found.items()}
    def switch(self,name):
        if self.d.get('shared'):
            page=self.d['lookup'][name]
            cat.switch(self.d['shared'],'倉庫',page,self.guard,search_only=self.d.get('search_only',False),slow=getattr(self,'slow_tabs',False))
            self.log('核對倉庫 '+name)
            return
        self.move(self.p['停靠點']);self.wait()
        pos=self.verify()[name]
        self.click(pos);self.move(self.p['停靠點']);self.wait()
        self.verify(name);self.log('核對頁名 '+name)
    def frame(self):
        self.move(self.p['停靠點']);self.wait(.16)
        return ImageGrab.grab().convert('RGB')
    def bag_cells(self):
        import geometry
        frame=self.frame()
        if frame.size!=(1920,1080):stop('背包解析度不符')
        d=cat.defaults()
        geometry.grid(frame,'倉庫',d)
        if not d.get('bag_ok'):stop('背包格線無法確認，請移開遮擋')
        if max(abs(a-b) for a,b in zip(d['box']['背包'],cat.defaults()['box']['背包']))>5:stop('背包位置異常')
        if not hasattr(self,'bag_box'):self.bag_box=d['box']['背包'][:]
        if max(abs(a-b) for a,b in zip(d['box']['背包'],self.bag_box))>4:stop('背包格線已變動')
        d['box']['背包']=self.bag_box
        return [p for _,_,p in cat.occupied(frame,d,'背包')]
    def special_step(self,s,pts,dry):
        special.execute(self,s,pts,dry,cancel)
    def affinity_batch(self,points):
        import numpy as np
        threshold=cat.defaults()['threshold']
        def check(delay=0):
            if cancel.wait(delay) or game()!=self.g or ctl.held('stop',held) or not held(17) or any(held(v) for v in (1,2,16,18)):
                stop('相容性存倉中止，請核對背包')
        from tile_capture import tile_reader
        if not points:return 0
        u=c.windll.user32
        move=max(.018,ctl.ms('move'))
        settle=max(.04,move,ctl.ms('storewait'))
        self.guard()
        with tile_reader() as read:
            def occupied(p):
                return np.percentile(read(p).max(axis=2),95)>=threshold
            def position(p):
                if not u.SetCursorPos(*p):stop('滑鼠定位失敗')
            try:
                a.keyDown('ctrl',_pause=False)
                check(max(.075,ctl.ms('ctrl')))
                position(points[0])
                check(move)
                for i,p in enumerate(points):
                    if not occupied(p):return i
                    check()
                    if tuple(a.position())!=tuple(p):stop('滑鼠位置變動')
                    try:
                        u.mouse_event(2,0,0,0,0)
                        time.sleep(.012)
                    finally:u.mouse_event(4,0,0,0,0)
                    check()
                    # Overlap the next cursor settling time with the previous item's update.
                    position(points[i+1] if i+1<len(points) else self.p['停靠點'])
                    check(settle)
                    for attempt in range(11):
                        if not occupied(p):break
                        if attempt==10:return i
                        check(.02)
                return len(points)
            finally:a.keyUp('ctrl',_pause=False)
    def transfer_items(self,points,store):
        self.guard()
        def check(t):
            if cancel.wait(t) or game()!=self.g or ctl.held('stop',held) or not held(17) or bool(held(16))!=store or any(held(v) for v in (1,2,18)):
                stop('物品移動中止，請核對背包')
        try:
            a.keyDown('ctrl')
            if store:a.keyDown('shift')
            check(max(.10,ctl.ms('ctrl')))
            for p in points:
                check(0);a.moveTo(*p);check(ctl.ms('move'))
                if tuple(a.position())!=tuple(p):stop('滑鼠位置變動')
                a.click();check(max(.06,ctl.ms('storewait' if store else 'takewait')))
        finally:
            try:
                if store:a.keyUp('shift')
            finally:a.keyUp('ctrl')
        self.wait(max(.55,self.delay))
    def ctrl_click(self,p,button):
        self.move(p)
        try:
            a.keyDown('ctrl')
            if cancel.wait(max(.1,ctl.ms('ctrl'))) or ctl.held('stop',held) or game()!=self.g or not held(17) or any(held(i) for i in (1,2,16,18)) or tuple(a.position())!=tuple(p):
                stop('停止移動通貨')
            a.click(button=button)
        finally:a.keyUp('ctrl')
        self.wait(max(.55,self.delay))
    def prepare(self,s,dry):
        self.slow_tabs=special.active(s)
        if not dry:
            if special.active(s):self.stock.change(None)
            else:self.stock.prepare(s)
        self.index+=1
        self.r,self.rh=map(int,s.get('shape','1x1').split('x'))
        self.r*=int(self.d['opts'][2]);self.rh*=int(self.d['opts'][2])
        if self.d.get('shared'):
            import catalog
            d=self.d['shared'];k=self.d['lookup'][s['tab']]['type']
            w,h=map(int,s['shape'].split('x'))
            cells=catalog.coords(d,k);n=catalog.sizes[k][0]

            pts={(i,j):p for i,j,p in cells}
            self.cells=[tuple(round((a+b)/2) for a,b in zip(pts[i,j],pts[i+w-1,j+h-1])) for i in range(1,n-w+2,w) for j in range(1,n-h+2,h)]
            self.r=round(w*(pts[2,1][0]-pts[1,1][0])/2);self.rh=round(h*(pts[1,2][1]-pts[1,1][1])/2)
        self.switch(s['tab']);self.search(tg.query(s));self.verify(s['tab'])
        self.log('目標方式 ｜ '+s.get('mode',tg.REGEX))
    def check(self,s):self.move(self.p['停靠點']);self.wait();self.verify(s['tab'])
    def grab(self):
        self.move(self.p['停靠點']);self.wait()
        x=min(p[0] for p in self.cells)-self.r;y=min(p[1] for p in self.cells)-self.rh
        im=ImageGrab.grab((x,y,max(p[0] for p in self.cells)+self.r+1,max(p[1] for p in self.cells)+self.rh+1),all_screens=True)
        return im,x,y
    def highlighted(self,s):
        import pickup
        self.move(self.p['停靠點']);self.wait()
        frame=ImageGrab.grab()
        k,items,_,_,_=pickup.plan(frame,int(self.d['opts'][3]),None,self.guard,craft_at=(330,400))
        if k!=self.d['lookup'][s['tab']]['type']:stop('倉庫類型已變更')
        dims=tuple(map(int,s['shape'].split('x')))
        if any((w,h)!=dims for _,w,h,_ in items):stop('高亮物品與步驟尺寸不符')
        return [p for p,w,h,_ in items],frame
    def preview(self,frame,pts):
        draw=ImageDraw.Draw(frame)
        for x,y in pts:draw.ellipse((x-5,y-5,x+5,y+5),fill='cyan')
        frame.crop((0,100,665,795)).save(shot_cache.shot('preview',self.index))
    def scan(self,s):
        hud.post('偵測地圖中 ｜ '+s['tab'] if s.get('kind')=='換界石' else '偵測物品中 ｜ '+s['tab'])
        self.verify(s["tab"])
        if self.d.get('shared'):
            if s.get('mode')==tg.LAST:
                self.move(self.p['停靠點']);self.wait()
                frame=ImageGrab.grab()
                import pickup
                if pickup.layout(frame)[0][0]!=self.d['lookup'][s['tab']]['type']:stop('倉庫類型已變更')
                pts=list(s['_previous'])
                self.preview(frame,pts)
                return pts
            pts,frame=self.highlighted(s)
            self.preview(frame,pts)
            return pts
        def shot():
            im,x,y=self.grab()
            return [p for p in self.cells if bright(im,(p[0]-x,p[1]-y),self.r,self.t,self.rh)],im,x,y
        first=shot()[0];pts,im,x,y=shot()
        if first!=pts:stop('連續兩次掃描結果不同')
        draw=ImageDraw.Draw(im)
        for X,Y in pts:draw.ellipse((X-x-4,Y-y-4,X-x+4,Y-y+4),fill='cyan')
        im.save(shot_cache.shot('preview',self.index))
        return pts
    def apply_round(self,s,pts):
        cur=s['currency']
        bag,available=self.stock.reserve_round(s,len(pts))
        pts=pts[:available]
        mode=s.get('mode',tg.REGEX)
        self.verify(s['tab'])
        if mode==tg.LAST:
            frame=self.frame()
            for p in pts:
                if not tg.same_icon(frame,p,s['_previous'][p]):stop('上一步物品圖示已變動，停止 '+str(p))
        reference=self.stock.stack_snapshot()
        self.stock.confirm(bag)
        hud.post(f"{s['tab']} ｜ 使用{cur}中 · {len(pts)} 格")
        self.click(bag,'right')
        try:
            a.keyDown('shift')
            def checked(t):
                if cancel.wait(t) or ctl.held('stop',held) or game()!=self.g or not held(16) or any(held(i) for i in (1,2,17,18)):
                    stop('通貨操作中止，請確認游標')
            checked(max(.065,ctl.ms('ctrl')))
            for p in pts:
                checked(0);a.moveTo(*p);checked(ctl.ms('move'))
                if tuple(a.position())!=p:stop('滑鼠位置變動')
                a.click();checked(ctl.ms('item'))
        finally:a.keyUp('shift')
        self.move(self.p['停靠點'])
        self.log(f"{s['tab']} ｜ {cur} 已送出 {len(pts)} 次點擊，移開游標後核對")
        self.wait()
        spent=self.stock.settle_round(s,len(pts),reference,mode==tg.REGEX)
        if s.get('_save'):
            self.verify(s['tab'])
            frame=self.frame()
            for p in pts:s['_done'][p]=tg.icon(frame,p)
        return len(pts),spent
def runner(d,dry):
    try:
        navigate.enter('倉庫',cancel)
        hud.post('試掃中' if dry else '製作流程執行中')
        worker=IO(d)
        if dry=='learn':
            worker.learn();return
        worker.move(worker.p['停靠點']);worker.wait()
        worker.verify()
        process(tabs.expand(d),worker,dry)
        if not dry:worker.stock.change(None)
        if not dry and d.get('finish_forge'):q.put(('forge',None))
        log('試掃完成，請查看「快取／製作流程」' if dry else '流程完成')
    except Exception as e:log('中止：'+str(e))
    finally:q.put(None)
def row():
    b=ttk.Frame(work);b.pack(fill='x',padx=14,pady=4);return b
def btn(b,s,f):ttk.Button(b,text=s,command=f).pack(side='left',padx=2)
def box(b,label,val='',width=11,values=()):
    ttk.Label(b,text=label).pack(side='left',padx=3)
    z=ttk.Combobox(b,width=width,values=values);z.set(val);z.pack(side='left');return z
def launch(name):
    global child
    if busy or child and child.poll() is None:return
    helper.suspend()
    child=subprocess.Popen([sys.executable,str(base/name)],cwd=str(base))
side=tk.Frame(root,bg='#1c1d23',width=208)
side.pack(side='left',fill='y')
side.pack_propagate(False)
work=ttk.Frame(root,padding=(10,4))
work.pack(fill='both',expand=True)
tk.Label(side,text='POE2  /  工作台',font=('Microsoft JhengHei UI',15,'bold'),fg='white',bg='#1c1d23').pack(pady=(22,6))
tk.Label(side,text='Beta v1.0',fg='#a7afc7',bg='#1c1d23').pack(pady=(0,24))
def nav(label,command,current=False):
    ttk.Button(side,text=label,command=command,style='Current.TButton' if current else 'Nav.TButton').pack(fill='x',padx=10,pady=3)
b=row()
ttk.Label(b,text='流程編輯',font=('Microsoft JhengHei UI',19,'bold')).pack(side='left',padx=4,pady=8)
for title,action,skin in [('停止',cancel.set,'Stop.TButton'),('▶  執行流程',lambda:start(False),'Run.TButton'),('試掃（不消耗）',lambda:start(True),'TButton')]:
    ttk.Button(b,text=title,command=action,style=skin).pack(side='right',padx=5)
def setup():
    global editing,capture
    if busy or child and child.poll() is None:return log('請先關閉助手及商店，再改設定')
    helper.suspend();editing=True;capture=None
    try:ctl.editor(root);a.PAUSE=ctl.ms('pause');summary()
    finally:editing=False
def basic(kind):
    global editing,capture
    if busy or child and child.poll() is None:return log('請先關閉子助手')
    import setup_ui
    helper.suspend();editing=True;capture=None
    try:setup_ui.panel(root,game,held,bank,batch,refresh,helper)
    finally:
        editing=False
        if kind=='倉庫':shared.set(True);refresh()
nav('▤　製作工作台',lambda:canvas.focus_set(),True)
nav('▦　倉庫助手',lambda:basic('倉庫'))
nav('＋　藥劑助手',lambda:(helper.root.deiconify(),helper.root.lift()))
nav('◇　商店降價',lambda:launch('shop.py'))
nav('◆　鑄匠台三換一',lambda:launch('forge_auto_912.py'))
nav('.*　Regex 工具',lambda:os.startfile(str(base/'Regex.html')))
nav('⚙　基礎設定',setup)
nav('▣　設定資料夾',lambda:os.startfile(str(base)))
shared=tk.BooleanVar(value=True)
batch=tk.StringVar(value=cfg.get('batch',''))
b=row()
bank=box(b,'通貨來源',cfg.get('bank',''),18)
bank.state(['readonly'])
ttk.Label(b,text='勾選目標倉庫，每一步跑完所有勾選頁再進下一步。用量上限按每頁、每步計算，0 為無上限。').pack(side='left',padx=12)
targets=row()
checks=[]
keys=['mode','regex','currency','special','dest','kind','cap','rounds','shape']
rows=[]
def sync():
    cfg['steps']=[]
    for fields in rows:
        s={k:(z.get() if k=='dest' else z.get().strip()) for k,z in fields.items()}
        for k in ('cap','rounds'):
            if s[k].isascii() and s[k].isdigit() and len(s[k])<10:s[k]=int(s[k])
        if s['mode']!=tg.REGEX:s['rounds']=1
        s['tab']=batch.get().split(',')[0]
        cfg['steps'].append(s)
        if s['regex'] and s['regex'] not in cfg['regex']:cfg['regex'].append(s['regex'])
    cfg.update(bank=bank.get(),batch=batch.get())
    cfg['points'].setdefault('停靠點',[1020,750])
def choose():
    batch.set(','.join(n for n,v in checks if v.get()))
    sync()
def refresh():
    known=cat.load()['pages']['倉庫']
    banks=[p['name'] for p in known if p['type']=='通貨']
    bank.configure(values=banks)
    if bank.get() not in banks:bank.set(banks[0] if len(banks)==1 else '')
    for z in targets.winfo_children():z.destroy()
    checks.clear()
    for p in known:
        if p['type'] not in ('小倉','大倉'):continue
        n=p['name'];v=tk.BooleanVar(value=n in batch.get().split(','))
        i=len(checks);checks.append((n,v))
        ttk.Checkbutton(targets,text=n,variable=v,command=choose).grid(row=i//10,column=i%10,sticky='w',padx=4)
    if not checks:ttk.Label(targets,text='請先校準一般倉庫。再勾選目標頁。').pack()
    choose()
def test_search(field):
    global busy,capture
    try:r=tg.query({k:z.get() for k,z in field.items()})
    except ValueError:return log('請重新選擇目標方式')
    if busy or child and child.poll() is None:return log('請先停止其他操作')
    if not r:return log('請先填寫這一步的 Regex')
    selected=[n for n,v in checks if v.get()]
    if not selected:return log('請先勾選要測試的目標倉庫')
    save();capture=None;helper.suspend();cancel.clear();busy=True
    def run():
        try:
            navigate.enter('倉庫',cancel)
            log('測試搜尋中 ｜ '+selected[0])
            io=IO.__new__(IO);io.g=game();io.p={'停靠點':[1020,750]};io.delay=.3
            tabs.preview_search(io,cat.load(),selected,r)
            log(selected[0]+' ｜ 已核對搜尋文字 ｜ '+r)
        except Exception as ex:log('搜尋測試停止 ｜ '+str(ex))
        finally:q.put(None)
    threading.Thread(target=run,daemon=True).start()
def change(i,op):
    if busy:return
    sync();steps=cfg['steps']
    if op=='add':steps.append(dict(regex='',currency='',kind='換界石',cap=5,rounds=1,shape='1x1'))
    elif op=='del':steps.pop(i)
    elif 0<=i+op<len(steps):steps[i],steps[i+op]=steps[i+op],steps[i]
    drawsteps()
    if op=='add':
        canvas.update_idletasks();canvas.yview_moveto(1);rows[-1]['regex'].focus_set()
b=row();btn(b,'＋ 新增步驟',lambda:change(0,'add'))
ttk.Label(b,text='特殊工藝按件數計，0 代表全部。鑄匠台每 3 件一組，未成組留在原頁。').pack(side='left',padx=10)
pane=ttk.Frame(work);pane.pack(fill='both',expand=True,padx=14)
canvas=tk.Canvas(pane,bg="#292b32",height=175,highlightthickness=0)
bar=ttk.Scrollbar(pane,orient='vertical',command=canvas.yview);bar.pack(side='right',fill='y')
hbar=ttk.Scrollbar(pane,orient='horizontal',command=canvas.xview);hbar.pack(side='bottom',fill='x')
canvas.configure(yscrollcommand=bar.set,xscrollcommand=hbar.set);canvas.pack(fill='both',expand=True)
inner=ttk.Frame(canvas);canvas.create_window((0,0),window=inner,anchor='nw')
inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
def drawsteps():
    for z in inner.winfo_children():
        z.unbind('<FocusOut>');z.destroy()
    rows.clear()
    for j,t in enumerate(['步','目標選擇方式','遊戲搜尋 Regex','通貨全名','特殊工藝','存入目標倉庫','物品種類','用量上限','輪數上限','寬×高','不消耗通貨','調整順序']):
        ttk.Label(inner,text=t,style="Column.TLabel").grid(row=0,column=j,sticky="ew")
    coins=currencies.choices(cfg['steps'])
    for i,s in enumerate(cfg['steps']):
        if s.get('mode',tg.REGEX) not in tg.MODES:
            s['mode']='請重新選擇'
            log(f'第 {i+1} 步舊目標方式已停用，請重新選擇目標方式')
        fields={};rows.append(fields);ttk.Label(inner,text=i+1).grid(row=i+1,column=0)
        for j,(k,width,options) in enumerate(zip(keys,[18,22,12,9,13,8,5,5,5],[tg.MODES,cfg['regex'],coins,['無','鑄匠台','移動物品'],None,['換界石','碑牌','鞋子'],None,None,['1x1','1x2','1x3','1x4','2x1','2x2','2x3','2x4','4x2']]),1):
            if k=='dest':
                z=destinations.Picker(inner,s.get(k),sync)
                z.grid(row=i+1,column=j,padx=2,pady=4);fields[k]=z
                continue
            z=ttk.Combobox(inner,width=width,values=options or []) if options is not None else ttk.Entry(inner,width=width)
            if k=='currency':z.configure(height=16)
            z.insert(0,str(s.get(k,{'mode':tg.REGEX,'special':'無','dest':''}.get(k,'1x1'))))
            if k in ('mode','shape','special','dest'):z.state(['readonly'])
            z.grid(row=i+1,column=j,padx=2,pady=4);fields[k]=z
            z.bind('<FocusOut>',lambda e:sync())
            z.bind('<<ComboboxSelected>>',lambda e:sync())
        test=ttk.Button(inner,text='測試搜尋',width=8,command=lambda f=fields:test_search(f))
        test.grid(row=i+1,column=10)
        def adjust(event=None,f=fields,t=test):
            mode=f['mode'].get()
            use=f['special'].get()!='無'
            f['currency'].configure(state='disabled' if use else 'normal')
            f['dest'].configure(state='normal' if use else 'disabled')
            if use:f['currency'].set('')
            if event and event.widget==f['special'] and use and not f['dest'].get() and f['cap'].get()=='5':
                f['cap'].delete(0,'end');f['cap'].insert(0,'0')
            f['regex'].configure(state='disabled' if mode==tg.LAST else 'normal')
            f['rounds'].configure(state='normal')
            if mode!=tg.REGEX or use:
                f['rounds'].delete(0,'end');f['rounds'].insert(0,'1');f['rounds'].configure(state='disabled')
            t.configure(state='disabled' if mode==tg.LAST else 'normal')
            if event:sync()
        fields['special'].bind('<<ComboboxSelected>>',adjust)
        fields['mode'].bind('<<ComboboxSelected>>',adjust)
        adjust()
        actions=ttk.Frame(inner);actions.grid(row=i+1,column=11)
        for label,op in [('↑',-1),('↓',1),('刪除','del')]:
            ttk.Button(actions,text=label,width=3,command=lambda i=i,o=op:change(i,o)).pack(side='left')
b=row();opts=[box(b,k,v,5) for k,v in zip(['欄','列','邊框半徑 px','亮度門檻','等待 ms'],cfg['opts'])]
for field in b.winfo_children()[:6]:field.pack_forget()
def save():
    sync()
    cfg['finish_forge']=finish_forge.get()
    cfg.update(bank=bank.get().strip(),batch=batch.get().strip())
    cfg['opts']=[z.get() for z in opts];file.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
import profiles
profiles.folder(profiles.BASIC)
def flow_snapshot():
    save()
    return {k:cfg[k] for k in ('steps','regex','opts','bank','batch','finish_forge')}
def restore_flow(data):
    if not isinstance(data['steps'],list) or not all(isinstance(s,dict) for s in data['steps']) or not isinstance(data['regex'],list) or len(data['opts'])!=5 or not isinstance(data['batch'],str):raise ValueError('工作台設定檔格式錯誤')
    helper.suspend()
    cfg.update({k:data[k] for k in ('steps','regex','opts','bank','batch','finish_forge')})
    finish_forge.set(cfg['finish_forge'])
    batch.set(cfg['batch']);bank.set(cfg['bank'])
    for z,v in zip(opts,cfg['opts']):z.set(v)
    drawsteps();refresh();save()
    log('已載入工作台設定，請核對目標倉庫與流程。')
profiles.bar(b,profiles.FLOW,flow_snapshot,restore_flow,lambda:busy or editing or (child and child.poll() is None))
def preset(out):
    save()
    if out:
        path=filedialog.asksaveasfilename(defaultextension='.json')
        if path:pathlib.Path(path).write_bytes(file.read_bytes())
    else:
        path=filedialog.askopenfilename(filetypes=[('流程','*.json')])
        if path:
            d=json.loads(pathlib.Path(path).read_text(encoding='utf8'))
            if not all(k in d for k in ['opts','steps','points','regex']):return
            cfg.clear();cfg.update(d);finish_forge.set(bool(d.get('finish_forge')))
            batch.set(cfg.get('batch',''));bank.set(cfg.get('bank','通貨'))
            for z,v in zip(opts,cfg['opts']):z.set(v)
            drawsteps();refresh();save()
b=row();ttk.Label(b,text='背包自動尋找通貨 ｜ Ctrl＋右鍵整批取出 ｜ 缺貨或扣量不符即停').pack(side='left',padx=6);btn(b,'儲存方案',lambda:preset(True));btn(b,'載入方案',lambda:preset(False))
def start(dry):
    global busy,capture
    if busy or not cfg['steps'] or child and child.poll() is None:return log('先建立步驟並關閉其他助手')
    save();capture=None
    if not batch.get():return log('請勾選目標倉庫')
    need=not dry and any(not special.active(st) for st in cfg['steps'])
    try:
        tg.validate(cfg['steps'])
        special.validate(cfg['steps'],batch.get().split(','),cat.load()['pages']['倉庫'])
    except ValueError as e:return log(str(e))
    for i,step in enumerate(cfg['steps'],1):
        if (not dry and not special.active(step) and not step.get('currency')) or not all(step.get(k) for k in ('kind','shape')) or not isinstance(step['cap'],int) or not isinstance(step['rounds'],int) or step['rounds']<1:
            return log(f'步驟 {i} 請填妥通貨及種類。用量須為非負整數，輪數至少 1。')
    try:labels=tabs.pages(dict(cfg,bank='（不取用通貨）') if dry is True else cfg)
    except ValueError as e:return log(str(e))
    refresh()
    names=[]
    runtime=json.loads(file.read_text(encoding='utf8'))
    if shared.get() and dry!='learn':
        d=cat.load();lookup={r['name']:r for r in d['pages']['倉庫']}
        required=labels if need else labels[1:]
        if dry is True:runtime['bank']=labels[0]
        if any(sum(p['name']==n for p in d['pages']['倉庫'])>1 for n in required):return log('目標頁同名，請先在校準清單中取不同名稱')
        if any(n not in lookup or 'active' not in lookup[n] for n in required):return log('請先進入一般倉庫自動讀取')
        if (need and lookup[labels[0]]['type']!='通貨') or any(lookup[n]['type'] not in ('小倉','大倉') for n in labels[1:]):return log('請確認通貨頁及倉庫類別')
        runtime.update(shared=d,lookup=lookup)
        runtime['points'].update({'首格':d['box']['小倉'][:2],'末格':d['box']['小倉'][2:]})
        runtime['opts'][:2]=['12','12']
        runtime['rect']=[0,0,1920,1080]
        runtime['points']['停靠點']=[1020,750]
        if need:
            slots=d.get('currency_slots',{}).get(runtime['bank'],{})
            if not slots:return log('請在一般倉庫設定偵測「'+runtime['bank']+'」通貨位置')
            for step in runtime['steps']:
                if special.active(step):continue
                if step['currency'] not in slots:return log('沒有對應固定通貨格 ｜ '+step['currency'])
    else:return log('請使用一般倉庫自動校準')
    if not dry and not messagebox.askyesno('確認消耗',tabs.summary(cfg)+'\n鑄匠台會消耗原料，獻祭無法撤銷。特殊工藝上限以原料件數計，0 為全部。\nCtrl＋右鍵會取滿空格。換通貨時整批退回背包內同名通貨（含原有堆疊），流程結束也會退回。\nRegex 與上一步模式不逐件讀取種類及詞數。已試掃並核對所有頁面？'):return
    if dry is True:log('試掃目標 ｜ '+' → '.join(labels[1:]))
    elif not dry:log(tabs.summary(cfg))
    helper.suspend();busy=True;cancel.clear();threading.Thread(target=runner,args=(runtime,dry),daemon=True).start()
b=row()
ttk.Label(b,text='執行紀錄',foreground='#78e9be').pack(side='left',padx=8)
btn(b,'開啟快取資料夾',lambda:os.startfile(str(shot_cache.folder())))
finish_forge=tk.BooleanVar(value=cfg.get('finish_forge',False))

ttk.Checkbutton(b,text='最後接重鑄三換一',variable=finish_forge).pack(side='left')
console=tk.Text(work,height=5,bg='#1c1d23',fg='#cee6e4',relief='flat',padx=14,pady=8,font='TkTextFont');console.pack(fill='x',padx=14,pady=10)
import POE2_Helper as helper
conflict=False
helper.paused=lambda:bool(conflict or editing or busy or capture or (child and child.poll() is None))
helper.report=log
def summary():
    global conflict
    conflict=False
    try:ctl.validate(ctl.cfg)
    except ValueError as ex:
        conflict=True;log("助手暫停，請修改基礎設定 ｜ "+str(ex));return
    helper.updatekeys()
    log('倉庫助手已啟用 ｜ '+helper.keyrow.cget('text')+' ｜ '+ctl.take_mode())
    log('  '.join(ctl.title(k)+' '+n for k,n in [('dry','試掃'),('run','執行確認'),('stop','全停')]))
def poll():
    global busy,capture,previous
    if editing or child and child.poll() is None:
        root.after(50,poll);return
    current={k for k in ['dry','run'] if ctl.held(k,held)}
    new=current-previous;previous=current
    if new and not conflict and helper.capture is None and not busy and not capture and not ctl.held('stop',held):
        try:
            if not navigate.owned():game()
        except Exception:pass
        else:
            if 'run' in new:root.lift();root.focus_force()
            start('dry' in new)
    if ctl.held('stop',held):cancel.set();capture=None
    if capture and ctl.held('mark',held):
        try:
            rect=game()[1:]
            if cfg.get('rect',rect)!=rect:stop('視窗位置改變，請還原或備份後移除 flow.json')
            if capture.startswith(('頁名/','頁籤列')):cfg.pop('models',None)
            cfg['rect']=rect;cfg['points'][capture]=list(a.position());save();log('已記錄 '+capture)
        except Exception as e:log(e)
        capture=None
    while not q.empty():
        x=q.get()
        if x is None:busy=False
        elif isinstance(x,tuple) and x[0]=='forge':
            root.after(120,lambda:launch('forge_auto_912.py') if not cancel.is_set() else None)
        elif isinstance(x,tuple):
            cfg['models']=x[1];save();log('頁名學習完成：'+', '.join(x[1]))
        else:console.insert('end',x+'\n');console.see('end')
    root.after(40,poll)
if shared.get():
    pg=cat.load()['pages']['倉庫']
    banks=[p['name'] for p in pg if p['type']=='通貨']
    if len(banks)==1:bank.set(banks[0])
    chosen=[p['name'] for p in pg if p.get('use') and p['type'] in ('小倉','大倉')]
    if 'batch' not in cfg or (not cfg['batch'] and cfg.get('steps') and cfg['steps'][0].get('tab')):batch.set(','.join(dict.fromkeys(s['tab'] for s in cfg['steps'])) if cfg['steps'] else ','.join(chosen))
for warning in shot_cache.migrate():log('舊截圖未移動 ｜ '+warning)
drawsteps();refresh();summary();poll();helper.poll()
def close():
    cancel.set();save();root.destroy()
root.protocol('WM_DELETE_WINDOW',close);
def report_ready():
    if not root.winfo_viewable():
        root.after(100,report_ready)
        return
    signal=os.environ.pop('POE_WORKBENCH_READY','')
    if signal:
        pathlib.Path(signal).touch()
root.after_idle(report_ready)
root.mainloop()
