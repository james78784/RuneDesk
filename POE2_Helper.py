import hud,navigate
"""Windows 10/11, Python 3.10+, Pillow. See README.txt."""
import ctypes as c, time, json, pathlib, os, math
from ctypes import wintypes as w
from PIL import Image, ImageGrab, ImageDraw
import tkinter as tk
from tkinter import simpledialog
u=c.windll.user32
u.SetProcessDPIAware()
u.GetForegroundWindow.restype=w.HWND
u.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
u.ClientToScreen.argtypes=[w.HWND,c.POINTER(w.POINT)]
u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
k=c.windll.kernel32
k.OpenProcess.restype=w.HANDLE
k.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]
k.CloseHandle.argtypes=[w.HANDLE]
def game():
    h=u.GetForegroundWindow()
    pid=w.DWORD()
    u.GetWindowThreadProcessId(h,c.byref(pid))
    handle=k.OpenProcess(4096,False,pid)
    if not handle:return
    try:
        s=c.create_unicode_buffer(2048)
        if not k.QueryFullProcessImageNameW(handle,0,s,c.byref(w.DWORD(2048))):return
        if not os.path.basename(s.value).lower().startswith('pathofexile'):return
    finally:k.CloseHandle(handle)
    r,p=w.RECT(),w.POINT()
    if u.GetClientRect(h,c.byref(r)) and u.ClientToScreen(h,c.byref(p)):
        return h,p.x,p.y,r.right,r.bottom
def mouse():
    p=w.POINT()
    u.GetCursorPos(c.byref(p))
    return p.x,p.y
def down(v):return bool(u.GetAsyncKeyState(v)&32768)
def key(v,on):u.keybd_event(v,0,0 if on else 2,0)
def click(right=False):
    u.mouse_event(8 if right else 2,0,0,0,0)
    u.mouse_event(16 if right else 4,0,0,0,0)
def take(x,y,W,H):return ImageGrab.grab((x,y,x+W,y+H),all_screens=True).convert('RGB')
folder=pathlib.Path(os.getenv('LOCALAPPDATA'))/'RuneDesk'
folder.mkdir(exist_ok=True)
file=folder/'settings.json'
cfg=json.loads(file.read_text()) if file.exists() else {}
embedded=__name__!='__main__'
root=tk.Toplevel() if embedded else tk.Tk()
if embedded:root.withdraw()
paused=lambda:False
report=lambda msg:None
root.title('POE2  |  藥劑助手')
root.configure(bg='#152330')
def line(t,col='#edf4fa'):
    z=tk.Label(root,text=t,font=('Microsoft JhengHei UI',11),bg='#152330',fg=col,justify='left')
    z.pack(anchor='w',padx=18,pady=5)
    return z
line('POE2     /     藥劑助手','#7be4cb')
import controls as ctl
from repeat import Repeat
rep=Repeat()
import atexit
atexit.register(rep.stop)
actions={114:'store',115:'confirm',117:'craft',119:'test',120:'auto',121:'stop',123:'take',**{48+i:'pos'+str(i) for i in range(1,10)}}
hot=ctl.title
keyrow=line('   '.join(hot(k)+' '+n for k,n in [('store','存倉'),('craft','通貨'),('take','取出'),('confirm','確認')]))
otherrow=line('   '.join(hot(k)+' '+n for k,n in [('test','測試'),('auto','喝藥'),('stop','全停')]))
repeatlabel=line('連點關閉')
from flaskkeys import Output,label,valid
output=Output()
bindings=cfg.get('flasks',[49,50])
capture=None
def refreshkeys():
    for j,b in enumerate(buttons):b.config(text=label(bindings[j]))
def choose(j):
    global capture
    stop('按一下想用的鍵或手把按鈕，Esc 取消')
    refreshkeys()
    buttons[j].config(text='等待按鍵…')
    capture=(j,output.held(down),time.monotonic()+12)
def resetkeys():
    global capture
    capture=None;bindings[:]=[49,50];save();refreshkeys();stop('已還原 1、2')
def listen():
    global capture
    j,old,deadline=capture
    if down(27) or ctl.held('stop',down) or time.monotonic()>deadline or root.focus_displayof() is None:
        capture=None;refreshkeys();stop('已取消設定');return
    held=output.held(down)
    fresh=held-old
    capture=(j,held,deadline)
    if len(fresh)!=1:return
    v=fresh.pop()
    if v in (1,2) or v in [ctl.cfg[k]%1000 for k in actions.values() if ctl.cfg[k]<1000] or not valid(v,bindings[1-j]) or any(map(down,[16,17,18,91,92])):
        info.config(text='重複、保留或組合鍵，請換一個單鍵');return
    bindings[j]=v;capture=None;save();refreshkeys();stop('已儲存 '+label(v))
line('點選目前的按鍵，再按下新鍵。支援鍵盤、滑鼠側鍵與 XInput 手把。')
panel=tk.Frame(root,bg='#152330');panel.pack(pady=5)
buttons=[]
for idx in range(2):
    tk.Label(panel,text=('血瓶','魔瓶')[idx],bg='#152330',fg=('#ffacb9','#9fd4ff')[idx],font=('Microsoft JhengHei UI',11,'bold')).pack(side='left',padx=(10,2))
    b=tk.Button(panel,width=12,command=lambda i=idx:choose(i),bg=['#842a40','#23528b'][idx],fg='white',takefocus=False)
    b.pack(side='left',padx=4);buttons.append(b)
tk.Button(panel,text='還原 1、2',command=resetkeys,takefocus=False).pack(side='left')
refreshkeys()

quad=tk.BooleanVar(value=cfg.get('quad',False))
take_status=line(ctl.take_mode())
for hidden in (keyrow,repeatlabel,take_status):hidden.pack_forget()
limit=tk.Scale(root,from_=20,to=230,orient='horizontal',length=390)
limit.set(cfg.get('limit',95))
info=line('請先校準' if not cfg.get('orbs') else '已校準','#ffcd81')
status=line('喝藥已關閉')
plan=None
mode=0
last=[0,0];low=[0,0]
def save():
    cfg.update(flasks=bindings,quad=quad.get(),limit=limit.get())
    file.write_text(json.dumps(cfg))
preview=None
def close_preview():
    global preview
    if preview is not None:
        preview.destroy()
        preview=None

def show_preview(im,f,count):
    global preview
    from PIL import ImageTk
    close_preview()
    win=preview=tk.Toplevel(root)
    win.title('POE2 ｜ 操作預覽')
    win.configure(bg='#152330')
    labeltext={3:'存倉',6:'指定通貨',12:'反白取出'}[f]
    if f==3:labeltext+=' ｜ '+('Ctrl + Shift 指定目前頁' if ctl.cfg.get('store_shift') else 'Ctrl 一般存倉')
    if f==12 and plan:labeltext=f'{plan[4][0]} ｜ 高亮 {count+len(plan[4][4])} ｜ 青點取出 {count} ｜ 橘點略過 {len(plan[4][4])}'
    tk.Label(win,text=labeltext if f==12 else f'{labeltext} ｜ {count} 格    青色圓點為預定點擊位置',
             bg='#152330',fg='#7be4cb',font=('Microsoft JhengHei UI',13,'bold')).pack(pady=8)
    area=(1255,570,1920,875) if f==3 else (0,100,665,795)
    photo=ImageTk.PhotoImage(im.crop(area),master=win)
    view=tk.Label(win,image=photo,bd=0)
    view.image=photo
    view.pack()
    tk.Label(win,text=f'按 {hot("confirm")} 確認，按 {hot("stop")} 取消。60 秒內有效。',
             bg='#152330',fg='white').pack(pady=6)
    def cancel_preview(*args):
        if preview is win:stop('已取消預覽');hud.post('已取消預覽')
    def back(*args):
        if preview is win:close_preview()
    bar=tk.Frame(win,bg='#152330')
    bar.pack(pady=8)
    tk.Button(bar,text='隱藏預覽，保留待確認操作',command=back).pack(side='left',padx=6)
    tk.Button(bar,text='取消操作',command=cancel_preview).pack(side='left',padx=6)
    win.protocol('WM_DELETE_WINDOW',cancel_preview)
    win.bind('<Escape>',cancel_preview)
    win.lift()
    win.focus_force()

def stop(msg='已停止'):
    global mode,plan
    close_preview()
    rep.stop();mode=0;plan=None
    info.config(text=msg);status.config(text='喝藥已關閉')
def point(g,i):
    if cfg.get('size')!=list(g[3:]) or str(i) not in cfg:raise ValueError(f'請校準位置 {i}')
    a,b=cfg[str(i)]
    return g[1]+a,g[2]+b
import orbs,threading
from tkinter import ttk
from PIL import ImageTk
from queue import SimpleQueue
opts=cfg.get('potion',[
    dict(enabled=True,threshold=70,gap=ctl.cfg['hp'],lock=False,duration=3.0),
    dict(enabled=True,threshold=50,gap=ctl.cfg['mp'],lock=True,duration=4.0)])
fields=[];counts=[0,0];last_display=0
wrap=tk.Frame(root,bg='#152330');wrap.pack(fill='x',padx=14)
def titlecell(text,r,c):
    tk.Label(wrap,text=text,bg='#152330',fg='#c8dce4').grid(row=r,column=c,sticky='w',padx=4,pady=3)
def box_icon(on):
    icon=tk.PhotoImage(master=root,width=20,height=20)
    icon.put('#62dbc5' if on else '#a5b8c8',to=(1,1,19,19))
    if not on:icon.put('#152330',to=(3,3,17,17))
    else:
        for x,y in [(5+i,10+i) for i in range(4)]+[(8+i,13-i) for i in range(8)]:
            icon.put('#102636',to=(x-1,y-1,x+2,y+2))
    return icon
unchecked,checked_icon=box_icon(False),box_icon(True)
for j,name in enumerate(('生命','魔力')):
    titlecell(name,0,j+1);d={}
    for r,(option_name,caption) in enumerate([('enabled','啟用'),('threshold','低於百分比 %'),('lock','藥劑結束後再進行下一次藥劑'),('duration','持續時間（秒）')],1):
        if not j:titlecell(caption,r,0)
        if option_name in ('enabled','lock'):
            v=tk.BooleanVar(value=opts[j][option_name])
            z=tk.Checkbutton(wrap,variable=v,indicatoron=False,image=unchecked,selectimage=checked_icon,bg='#152330',activebackground='#23394c',selectcolor='#152330',relief='flat',overrelief='flat',bd=0,highlightthickness=0,cursor='hand2')
        else:
            v=tk.StringVar(value=str(opts[j][option_name]))
            z=ttk.Entry(wrap,width=10,textvariable=v)
        z.grid(row=r,column=j+1,padx=6,pady=3);d[option_name]=v
    fields.append(d)
def profile_snapshot():
    data=dict(flasks=list(bindings),potion=[{k:v.get() for k,v in d.items()} for d in fields])
    verify_profile(data)
    return data
def verify_profile(data):
    x,y=data['flasks']
    if not valid(x,y) or not valid(y,x) or len(data['potion'])!=2:raise ValueError('請檢查藥劑按鍵')
    for o in data['potion']:
        if not all(isinstance(o[k],bool) for k in ('enabled','lock')) or not 1<=int(o['threshold'])<=100 or not .1<=float(o['duration'])<=600:raise ValueError('請檢查藥劑門檻與持續時間')
def restore_profile(data):
    verify_profile(data)
    bindings[:]=data['flasks']
    for field,o in zip(fields,data['potion']):
        for k,v in field.items():v.set(o[k])
    refreshkeys()
    apply_settings()
def apply_settings():
    settings=[]
    for index,d in enumerate(fields):
        o={k:v.get() for k,v in d.items()}
        o.update(threshold=int(o['threshold']),gap=ctl.default[('hp','mp')[index]],duration=float(o['duration']))
        if not (1<=o['threshold']<=100 and .1<=o['duration']<=600):
            raise ValueError('門檻 1–100%，持續 0.1–600 秒')
        settings.append(o)
    opts[:]=settings;cfg.update(potion=settings,need=1)
    ctl.cfg.update({k:ctl.default[k] for k in ('hp','mp','color','press','pad')})
    save()
def clear_for_calibration(g):
    import pyautogui as a
    def guard():
        if ctl.held('stop',down) or game()!=g or any(map(down,(1,2,16,17,18,27))):
            raise ValueError('校準取消，請確認遊戲視窗與按鍵')
    def scan():
        guard()
        im=navigate.np.asarray(ImageGrab.grab().convert('L'))
        if im.shape!=(1080,1920):raise ValueError('請使用主螢幕 1920×1080')
        return tuple(k for k in ('bank','shop','bench','bag') if navigate.find(im,k)) or (
            ('talk',) if navigate.panel(im)=='talk' else ())
    for _ in range(5):
        state=scan()
        time.sleep(.18)
        if scan()!=state:continue
        if not state:return
        hud.post('關閉面板，準備藥劑校準')
        guard();a.press('esc')
        for _ in range(6):
            time.sleep(.1);guard()
        for _ in range(15):
            if scan()!=state:break
            time.sleep(.1)
        else:raise ValueError('面板仍開啟，請確認後重試')
    raise ValueError('面板尚未穩定，請重試')
def calibrate():
    stop('校準中');hud.post('偵測生命與魔力球中')
    navigate.focus();time.sleep(.35)
    g=game()
    if not g or g[1:]!=(0,0,1920,1080):raise ValueError('請使用 1920×1080')
    clear_for_calibration(g)
    hud.post('偵測生命與魔力球中')
    img=ImageGrab.grab(orbs.BOX).convert('RGB')
    pts=orbs.calibrate(img)
    if ctl.held('stop',down):raise ValueError('已取消校準')
    if game()!=g:raise ValueError('校準中止')
    draw=ImageDraw.Draw(img)
    sample=Image.new('RGB',(440,220))
    for j,(x,y) in enumerate(pts):
        draw.ellipse((x-82,y-82,x+82,y+82),outline='cyan',width=2)
        draw.rectangle((x-20,y-78,x+20,y+78),outline='yellow')
        sample.paste(img.crop((x-110,0,x+110,220)),(220*j,0))
    win=tk.Toplevel(root);win.title('青圈為球體，黃框為取色範圍')
    photo=ImageTk.PhotoImage(sample);z=tk.Label(win,image=photo);z.image=photo;z.pack()
    def accept():
        cfg['orbs']=pts;save();win.destroy();info.config(text='藥劑校準已儲存');hud.post('藥劑校準完成')
    def discard():
        win.destroy();info.config(text='取消校準');hud.post('取消校準')
    ttk.Button(win,text='確認並儲存',command=accept).pack(side='left')
    ttk.Button(win,text='取消',command=discard).pack(side='right')
    win.protocol('WM_DELETE_WINDOW',discard);win.grab_set();win.lift();win.focus_force()
    hud.post('請核對藥劑校準預覽')
def command(f):
    global active
    try:
        if f==0:calibrate()
        elif f==1:apply_settings();info.config(text='已儲存藥劑設定')
        else:
            if mode!=2:navigate.focus()
            active=game();action(active,f)
    except Exception as err:stop(str(err));hud.post('藥劑 ｜ '+str(err))
bar=tk.Frame(root,bg='#152330');bar.pack(pady=10)
for name,val in [('自動校準',0),('啟動／停止',9),('儲存設定',1)]:
    ttk.Button(bar,text=name,command=lambda f=val:command(f)).pack(side='left',padx=2)
line('校準前請補滿生命與魔力。')
samples=SimpleQueue();reading=False;generation=0
def monitor(g):
    global reading,last_display
    if not samples.empty():
        seq,stamp,result=samples.get();reading=False
        if seq==generation and time.monotonic()-stamp<.35:
            if isinstance(result,Exception):raise result
            now=time.monotonic()
            labels=[]
            for j,v in enumerate(result):
                o=opts[j];delay=orbs.interval(o)
                low[j],ready=orbs.check(o,v,low[j],now-last[j],cfg['need'])
                if result[0] in (0,None):ready=False
                if mode==2 and ready and game()==g and not any(map(down,[16,17,18])) and not ctl.held('stop',down):
                    last[j]=time.monotonic();output.send(bindings[j]);counts[j]+=1
                remain=last[j]+delay-time.monotonic()
                state='關' if not o['enabled'] else '暫停' if result[0] in (0,None) or v is None else f'{remain:.1f}s' if remain>0 else '觸發' if ready else '待命'
                labels.append(('HP','MP')[j]+(' ?' if v is None else f' {v}%')+' '+state)
            if now-last_display>.15:
                last_display=now
                text=('測試 ' if mode==1 else '自動 ')+' ｜ '.join(labels)
                status.config(text=text+f'\n本次按鍵　血瓶 {counts[0]}　魔瓶 {counts[1]}');hud.post(text)
        else:
            low[:]=[0,0]
    if not reading:
        reading=True
        def read(seq,cal):
            stamp=time.monotonic()
            try:value=orbs.levels(ImageGrab.grab(orbs.BOX).convert('RGB'),cal)
            except Exception as e:value=e
            samples.put((seq,stamp,value))
        threading.Thread(target=read,args=(generation,cfg['orbs']),daemon=True).start()
def scan(g,f):
    import catalog,geometry
    d=catalog.load()
    if g[1:]!=(0,0,1920,1080):raise ValueError('請使用主螢幕 1920×1080 無邊框全螢幕')
    frame=take(*g[1:])
    typ=geometry.grid(frame,'倉庫',d)
    if not d.get('bag_ok') and f==3:raise ValueError('背包格線不明')
    if f!=3 and typ not in ('小倉','大倉'):raise ValueError('請開啟普通倉庫，格線不明')
    k='背包' if f==3 else typ
    n,m=catalog.sizes[k]
    x,y,X,Y=d['box'][k]
    dx,dy=(X-x)/(n-1),(Y-y)/(m-1)
    if min(dx,dy)<12 or abs(dx-dy)>max(dx,dy)*.12:raise ValueError('請重設首末格中心')
    rad=int(min(dx,dy)*.5)
    im=take(*g[1:])
    draw=ImageDraw.Draw(im)
    targets=[]
    if f==3:
        targets=[pos for _,_,pos in catalog.occupied(im,d,'背包')]
    for a in range(n if f!=3 else 0):
        for b in range(m):
            xx,yy=round(x+a*dx),round(y+b*dy)
            A,B=xx-g[1],yy-g[2]
            if f!=3:
                # Estimate border brightness on four sides, excluding corners.
                sides=[]
                for h,v in [(1,0),(-1,0),(0,1),(0,-1)]:
                    vals=[max(sum(im.getpixel((A+h*d+v*t,B+v*d+h*t)))/3 for d in range(rad-3,rad+1)) for t in range(-rad//2,rad//2)]
                    sides.append(sorted(vals)[len(vals)//2])
                if sorted(sides)[1]<limit.get():continue
                if f==6 and math.dist((xx,yy),point(g,9))<rad*1.5:continue
            targets.append((xx,yy))
    for xx,yy in targets:
        A,B=xx-g[1],yy-g[2]
        draw.ellipse((A-5,B-5,A+5,B+5),fill='cyan',outline='black')
    return targets,im
def run(g,f,pts,batch=None):
    hud.post({3:'存倉中',6:'使用通貨中',12:'取出高亮物品中'}[f])
    orig=mouse()
    def delay(t):
        end=time.monotonic()+t
        while time.monotonic()<end:
            if ctl.held('stop',down) or game()!=g:raise ValueError('已中止')
            time.sleep(max(0,min(.015,end-time.monotonic())))
    def check():
        if ctl.held('stop',down) or game()!=g or any(map(down,[16,17,18,1,2])):raise ValueError('中止操作')
    def move(p):
        check();u.SetCursorPos(*p);delay(ctl.ms('move'));check()
        if math.dist(mouse(),p)>4:raise ValueError('滑鼠移動，已停')
    try:
        if f==12:
            import pickup
            if not batch:raise ValueError('缺少取出清單')
            check()
            try:
                key(17,True)
                delay(max(.065,ctl.ms('ctrl')))
                def held_check():
                    if not down(17) or game()!=g or ctl.held('stop',down) or any(map(down,[16,18,1,2])):
                        raise ValueError('Ctrl 已鬆開或操作中斷，停止取出')
                held_check()
                before=take(1273,593,626,257)
                def press(p,retry=False):
                    held_check()
                    u.SetCursorPos(*p)
                    delay(max(ctl.ms('move'),.045 if retry else .022))
                    if math.dist(mouse(),p)>4:raise ValueError('滑鼠移動，已停')
                    held_check()
                    u.mouse_event(2,0,0,0,0)
                    try:delay(.012)
                    finally:u.mouse_event(4,0,0,0,0)
                    delay(max(ctl.ms('takewait'),.12 if retry else .05))
                for i,p in enumerate(pts):
                    press(p)
                    if i==0:
                        held_check()
                        u.SetCursorPos(1020,750)
                        delay(.04)
                        end=time.monotonic()+.85
                        while True:
                            held_check()
                            if pickup.bag_changed(before,take(1273,593,626,257)):break
                            if time.monotonic()>=end:
                                raise ValueError('首件未確認入包，已停。請確認游標是否拿著物品')
                            delay(.04)
                if batch:
                    remaining=pts
                    retries=0
                    for attempt in range(3):
                        held_check()
                        u.SetCursorPos(1020,750)
                        delay(.32)
                        frame=take(*g[1:])
                        count=pickup.bag_count(frame)
                        held_check()
                        if attempt==2 or count>=batch[3]:break
                        remaining=pickup.retry_points(batch,frame,limit.get(),remaining)
                        if not remaining:break
                        for p in remaining:
                            press(p,True)
                            retries+=1
                    final=f'背包辨識 {count}/60 格，預計 {batch[3]} 格，補點 {retries} 次'
                    if count<batch[3]:final+='，未達預計數，請核對'
            finally:
                key(17,False)
        elif f==3:
            import numpy as np
            shift=ctl.cfg.get('store_shift') is True
            check()
            def verify_keys():
                if (game()!=g or ctl.held('stop',down) or not down(17)
                    or bool(down(16))!=shift or any(map(down,[18,1,2]))):
                    raise ValueError('存倉按鍵或視窗已改變，已停止')
            def occupied(p):
                tile=np.asarray(take(p[0]-19,p[1]-19,38,38))
                return np.percentile(tile.max(axis=2),95)>=threshold
            import catalog
            threshold=catalog.load()['threshold']
            sent=0
            try:
                key(17,True)
                if shift:key(16,True)
                delay(max(.075,ctl.ms('ctrl')))
                for p in pts:
                    verify_keys()
                    if not occupied(p):continue
                    u.SetCursorPos(*p)
                    delay(max(.022,ctl.ms('move')))
                    verify_keys()
                    if math.dist(mouse(),p)>4:raise ValueError('滑鼠移動，已停')
                    u.mouse_event(2,0,0,0,0)
                    try:delay(.012)
                    finally:u.mouse_event(4,0,0,0,0)
                    delay(max(.05,ctl.ms('storewait')))
                    verify_keys()
                    if not sent:
                        u.SetCursorPos(1020,750)
                        delay(.065)
                        end=time.monotonic()+.85
                        while occupied(p):
                            verify_keys()
                            if time.monotonic()>=end:raise ValueError('首格未清空，已停止。請核對背包及游標')
                            delay(.04)
                    sent+=1
            finally:
                try:
                    if shift:key(16,False)
                finally:key(17,False)
            final=f'存倉已點擊 {sent} 次，請核對結果'
        elif f==6:
            check()
            def verify_shift():
                if game()!=g or ctl.held('stop',down) or not down(16) or any(map(down,[17,18,1,2,27])):
                    raise ValueError('已停止使用通貨，請確認游標')
            try:
                key(16,True)
                delay(max(.065,ctl.ms('ctrl')))
                for p in pts:
                    verify_shift()
                    u.SetCursorPos(*p)
                    delay(ctl.ms('move'))
                    verify_shift()
                    if math.dist(mouse(),p)>4:raise ValueError('游標移動，停止使用通貨')
                    u.mouse_event(2,0,0,0,0)
                    try:delay(.012)
                    finally:u.mouse_event(4,0,0,0,0)
                    delay(ctl.ms('item'))
            finally:key(16,False)
    finally:
        if game()==g:u.SetCursorPos(*orig)
    if f==3 or (f==12 and batch):
        stop(final);report(final);return
    stop(f'已嘗試 {len(pts)} 格，請核對結果')
def pickup_scan(g):
    import pickup
    if g[1:]!=(0,0,1920,1080):raise ValueError('請使用主螢幕 1920×1080 無邊框')
    def guard():
        if ctl.held('stop',down) or game()!=g or any(map(down,[16,17,18,1,2])):
            raise ValueError('取出已中止')
    def wait(seconds):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            guard();time.sleep(.008)
        guard()
    guard()
    u.SetCursorPos(1020,750);wait(.045)
    im=take(*g[1:])
    def diagnostic(label):
        import shot_cache
        try:
            dest=shot_cache.folder()/'高亮取出'
            dest.mkdir(exist_ok=True)
            im.crop((0,0,660,925)).save(dest/(label+'.png'))
        except OSError:pass
    try:result=pickup.plan(im,limit.get(),None,guard)
    except ValueError as exc:
        if '格線' in str(exc):diagnostic('格線不明')
        raise
    guard();u.SetCursorPos(1020,750)
    k,items,start,end,unknown=result
    if not items:
        diagnostic(k+'未命中')
        raise ValueError(f'{k} ｜ 沒有可放入的高亮物品，背包 {start}/60')
    draw=ImageDraw.Draw(im)
    for x,y in unknown:
        draw.ellipse((x-5,y-5,x+5,y+5),fill='orange',outline='black')
    for (x,y),w,h,_ in items:
        draw.ellipse((x-6,y-6,x+6,y+6),fill='cyan',outline='black')
    return result,im

def craft_step(g,confirm=False):
    global plan
    import pickup
    if g[1:]!=(0,0,1920,1080):raise ValueError('請使用主螢幕 1920×1080 無邊框')
    pos=mouse()
    def guard():
        if game()!=g or ctl.held('stop',down) or any(map(down,[1,2,16,17,18,27])):
            raise ValueError('通貨操作中止，請確認游標')
    def wait(sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            guard();time.sleep(.008)
        guard()
    guard()
    if confirm and (not plan or plan[1]!=6 or plan[4] is None):
        raise ValueError('請先完成兩次通貨按鍵')
    if not plan or plan[1]!=6:
        stop()
        if not (1271<=pos[0]<1902 and 590<=pos[1]<853):
            raise ValueError('第一次請指向背包內的通貨')
        guard()
        click(True)
        wait(ctl.ms('currency'))
        plan=(g,6,pos,time.monotonic()+60,None)
        info.config(text='已右鍵，請指向倉庫物品再按 '+hot('craft')+'，將套用至所有高亮物品')
        return
    if plan[4] is not None and not confirm:
        info.config(text='請按 '+hot('confirm')+' 確認或 '+hot('stop')+' 取消')
        return
    old=plan
    plan=None
    if confirm:
        close_preview()
        pos,expected=old[4]
    if old[0]!=g or time.monotonic()>old[3]:raise ValueError('請重新選擇通貨')
    if not (15<=pos[0]<651 and 124<=pos[1]<795):raise ValueError('請重新選擇通貨，第二次需指向倉庫物品')
    u.SetCursorPos(1020,750);wait(.12)
    frame=take(*g[1:])
    result=pickup.plan(frame,limit.get(),None,guard,craft_at=pos)
    items=result[1]
    guard()
    if not items:raise ValueError('沒有辨識到高亮物品，請確認通貨游標及搜尋條件')
    pts=[item[0] for item in items]
    if confirm:
        if not pickup.same_plan(result,expected):
            raise ValueError('通貨目標已改變，已停止，請重新選擇通貨')
    elif ctl.cfg.get('take_preview') is not False:
        draw=ImageDraw.Draw(frame)
        for x,y in pts:
            draw.ellipse((x-5,y-5,x+5,y+5),fill='cyan',outline='black')
        plan=(g,6,pts,time.monotonic()+60,(pos,result))
        info.config(text=f'通貨預覽 {len(pts)} 件，按 '+hot('confirm')+' 確認')
        show_preview(frame,6,len(pts))
        return
    run(g,6,pts)

def action(g,f):
    global plan,mode
    if f==9 and mode==2:
        stop('喝藥已關閉');hud.post('喝藥已關閉');return
    if f==6:
        hud.post('使用通貨中')
        craft_step(g)
        return
    if plan and plan[1]==6:
        if f==4 and plan[4] is not None:
            craft_step(g,confirm=True)
            return
        stop('已取消通貨操作，請確認游標')
        return
    if f in (8,9):
        close_preview()
        global generation
        mode=0;plan=None
        if not cfg.get('orbs'):raise ValueError('請先在藥劑助手自動校準')
        if not g or g[1:]!=(0,0,1920,1080):raise ValueError('遊戲位置已改變')
        apply_settings();generation+=1;counts[:]=[0,0]
        low[:]=[0,0]
        if f==9 and any(b in [ctl.cfg[k] for k in actions.values()] for b in bindings):raise ValueError('藥瓶與助手熱鍵重複，請重設')
        if f==9 and min(bindings)<0:output.initpad()
        mode=1 if f==8 else 2
        info.config(text='偵測測試中' if f==8 else '自動喝藥中')
    elif f==4:
        close_preview()
        rep.stop();old=plan;plan=None
        if not old or old[0]!=g or time.monotonic()>old[3]:raise ValueError('請重新預覽')
        _,kind,pts,_,settings=old
        if kind==12:
            result,_=pickup_scan(g)
            import pickup
            if not pickup.same_plan(result,settings):raise ValueError('分頁、物品或容量變動，請重新預覽')
            run(g,12,pts,result)
            return
        if settings!=(quad.get(),limit.get(),cfg.get('9')) or scan(g,kind)[0]!=pts:raise ValueError('選取已變動，請重新預覽')
        run(g,kind,pts)
    else:
        stop();save()
        if f==12:
            result,im=pickup_scan(g)
            k,items,start,end,unknown=result
            pts=[item[0] for item in items]
            report(f'{k} ｜ {len(pts)} 件，背包預估 {start} → {end}/60')
            if ctl.cfg.get('take_preview') is False:
                run(g,12,pts,result)
                return
            plan=(g,12,pts,time.monotonic()+60,result)
            info.config(text=k+' 請核對後按 '+hot('confirm'))
            show_preview(im,12,len(pts))
            return
        pts,im=scan(g,f)
        if not pts:raise ValueError('背包沒有偵測到物品' if f==3 else '未找到亮框，請確認搜尋及門檻')
        if f==3 and ctl.cfg.get('take_preview') is False:
            run(g,3,pts)
            return
        plan=(g,f,pts,time.monotonic()+60,(quad.get(),limit.get(),cfg.get('9')))
        info.config(text=f'{hot(actions[111+f])} 預覽 {len(pts)} 格，60 秒內回遊戲按 '+hot('confirm'))
        show_preview(im,f,len(pts))
prev=set();tick=0;active=None
def suspend():
    global capture,prev
    capture=None
    refreshkeys()
    stop('已暫停')
    prev={v for v,k0 in actions.items() if ctl.held(k0,down)}
def updatekeys():
    take_status.config(text=ctl.take_mode())
    for widget,entries in [(keyrow,[('store','存倉'),('craft','通貨'),('take','取出'),('confirm','確認')]),(otherrow,[('test','測試'),('auto','喝藥'),('stop','全停')])]:
        widget.config(text='   '.join(hot(k)+' '+n for k,n in entries))
    suspend()
def hide():
    suspend()
    root.withdraw()
if embedded:root.protocol('WM_DELETE_WINDOW',hide)
def poll():
    global prev,tick,active,mode
    new=set()
    try:
        if plan and time.monotonic()>plan[3]:stop("預覽逾時，請重新掃描");hud.post("預覽逾時，請重新掃描")
        if paused():
            if mode or plan or rep.enabled or capture:suspend()
            prev={v for v,k0 in actions.items() if ctl.held(k0,down)}
            root.after(30,poll);return
        if capture is not None:
            listen();root.after(20,poll);return
        keys={v for v,k0 in actions.items() if ctl.held(k0,down)}
        if any(v<60 for v in keys):keys={v for v in keys if v<60 or v==121}
        new=keys-prev;prev=keys
        g=game()
        if plan and plan[1]==6 and ((plan[4] is None and g!=plan[0]) or (g and (g!=plan[0] or any(map(down,[1,2,27]))))):
            stop('已取消通貨操作，請確認游標')
            new.clear()
        if new and 121 not in keys and not g and navigate.owned() and new & {114,115,117,119,120,123}:
            navigate.focus();g=game()
        if g and 121 not in keys and new & {114,123} and not plan:
            navigate.enter('助手')
            if g!=game():raise ValueError('遊戲視窗變更')
            hud.post('偵測背包中' if 114 in new else '偵測高亮物品中')
        if new and not g:report('未啟用遊戲視窗')
        if g and 121 not in keys and 117 in new and not plan:
            original=mouse()
            navigate.enter('助手')
            if game()!=g:raise ValueError('遊戲視窗變更')
            u.SetCursorPos(*original)
        if 121 in new:hud.post('已停止')
        if 121 in keys:stop()
        elif not g and mode and navigate.owned():
            status.config(text='暫停偵測，切回遊戲後繼續')
            low[:]=[0,0]
        elif not g or (mode and active!=g):
            if mode:stop('切換視窗，已關閉喝藥')
        elif any(v<60 for v in keys):
            for v in new & set(range(49,58)):
                stop()
                if cfg.get('size')!=list(g[3:]):
                    for old in range(1,10):cfg.pop(str(old),None)
                x,y=mouse();x-=g[1];y-=g[2]
                if not (4<x<g[3]-4 and 4<y<g[4]-4):raise ValueError('請指向遊戲內')
                cfg['size']=list(g[3:]);cfg[str(v-48)]=[x,y];save()
                info.config(text=f'位置 {v-48} 已記錄  ({x}, {y})')
        else:
            for v in new & {114,115,117,119,120,123}:
                action(g,v-111)
                report(hot(actions[v])+' ｜ '+info.cget('text'))
                break
            if mode and time.monotonic()>tick:
                monitor(g);tick=time.monotonic()+ctl.ms('color')
        if g and not plan and 121 not in keys and not rep.enabled:
            rep.toggle()
        rep.tick(g[0] if g and not plan else 0,down)
        repeatlabel.config(text='連點啟用中' if rep.enabled else '連點關閉')
        if g or not mode:active=g
    except Exception as e:
        stop(str(e));report('操作中止 ｜ '+str(e))
        if embedded and ('藥劑' in str(e) or new & {119,120}):root.deiconify();root.lift()
    root.after(5 if mode else 6 if rep.enabled else 22,poll)
if not embedded:
    hud.start(root);hud.watch(info)
    poll();root.mainloop()
