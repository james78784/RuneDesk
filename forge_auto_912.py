import hud,navigate
import ctypes,time,json,pathlib,threading,queue,math
ctypes.windll.user32.SetProcessDPIAware()
import tkinter as tk
from tkinter import ttk,messagebox
import win32gui,win32process,psutil,pyautogui as a,pyperclip as cb
from PIL import ImageGrab
import numpy as np
import controls as ctl,catalog,geometry,reforge
from forge_view import matches,patches,title,diff
a.PAUSE=ctl.ms("pause")
path=pathlib.Path(__file__).with_name('forge_settings.json')
default_path=path.with_name('forge1080.json')
root=tk.Tk();root.title('POE2 Beta v1.0 ｜ 鑄匠台三換一（自動）')
hud.start(root)
import desktop_style
desktop_style.apply(root)
events=queue.Queue();cancel=threading.Event()
busy=False;marks=[];prev=set()
names=['下方原料一','下方原料二','下方原料三','上方成品','獻祭按鈕']
def held(v):return bool(ctypes.windll.user32.GetAsyncKeyState(v)&32768)
def game():
    h=win32gui.GetForegroundWindow()
    pid=win32process.GetWindowThreadProcessId(h)[1]
    if not psutil.Process(pid).name().lower().startswith('pathofexile') or win32gui.GetWindowRect(h)!=(0,0,1920,1080):
        raise ValueError('請切回主螢幕 1920×1080 POE2')
    return h
def grab():return ImageGrab.grab((0,0,1920,1080)).convert('RGB')
import bench_io
def worker(job,data):
    try:
        if job=='cal':
            h=game();a.moveTo(1020,750);time.sleep(.35)
            if game()!=h or cancel.is_set():raise ValueError('校準取消')
            im=grab()
            if not matches(im,json.loads(default_path.read_text()),0,False):raise ValueError('請打開空鑄匠台再校準')
            path.write_text(json.dumps(dict(points=data,ref=patches(im,data).tolist(),title=title(im).tolist())),encoding='utf8')
            events.put('已儲存空台校準')
        elif job=='scan':
            io=bench_io.IO(cancel,events.put)
            if data is not None:io.quick,io.skip=data
            groups,skip=io.scan()
            if not groups:raise ValueError(f'沒有可執行的三件組，略過 {skip} 個候選位置')
            events.put((groups,skip))
            io.guard()
            reforge.execute(groups,io)
            events.put('本批完成，不會重新掃描成品')
    except Exception as exc:events.put('停止 ｜ '+str(exc))
    finally:events.put(None)
def launch(job,data=None):
    global busy
    busy=True;cancel.clear()
    threading.Thread(target=worker,args=(job,data),daemon=True).start()
def show(s):
    hud.post(s)
    console.insert('end',s+'\n');console.see('end')
def calibrate():
    global marks,cal
    if busy:return
    try:navigate.enter('鑄匠台')
    except Exception as e:show('停止 ｜ '+str(e));return
    marks=[];cal=True
    show('請打開空鑄匠台，依序指向下方三格、上方成品、獻祭按鈕中心，各按一次 '+ctl.title('mark'))
cal=False
def handle(key):
    global cal,marks
    if key=='stop':
        cancel.set();cal=False;show('已取消');return
    if busy:return
    if key=='forge' and not cal:
        if not navigate.owned():game()
        navigate.enter('鑄匠台')
    game()
    if cal:
        if key!='mark':return
        p=list(a.position())
        if not (20<=p[0]<1250 and 20<=p[1]<1055) or any(math.dist(p,o)<36 for o in marks):
            raise ValueError('位置過近或超出鑄匠台區域')
        show(names[len(marks)]+' '+str(p));marks.append(p)
        if len(marks)==5:
            cal=False;launch('cal',marks.copy())
        return
    if key=='forge':

        fast=quick.get()
        skip=int(reserve.get()) if fast else 0
        if not 0<=skip<60:raise ValueError('略過格數須為 0–59')
        tree.delete(*tree.get_children())
        show(f'單格快投，保留前 {skip} 格' if fast else '讀取基底與尺寸…')
        launch('scan',(fast,skip))
def poll():
    global prev,busy
    try:
        now={k for k in ('forge','mark','stop') if ctl.held(k,held)}
        new=now-prev;prev=now
        if new:handle('stop' if 'stop' in new else sorted(new)[0])
        while not events.empty():
            e=events.get()
            if e is None:busy=False
            elif isinstance(e,tuple):
                if cancel.is_set():continue
                groups,skip=e
                for i,g in enumerate(groups):
                    tree.insert('','end',iid=str(i),values=(i+1,g[0].base,'×'.join(map(str,g[0].size)),'  '.join(str(m.pos) for m in g)))
                show(f'自動執行 {len(groups)} 組，略過 {skip} 個候選位置')
            else:show(e)
    except Exception as exc:show(str(exc))
    root.after(30,poll)
def close():
    if busy:cancel.set();root.after(100,close)
    else:root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
ttk.Label(root,text='Beta v1.0  ｜  '+ctl.title('forge')+' 分組後立即獻祭     '+ctl.title('stop')+' 停止',padding=10).pack()
ttk.Label(root,text='單格快投不檢查種類、稀有度、污染或價格。請只放同類單格原料，獻祭不可復原。').pack()
bar=ttk.Frame(root,padding=10);bar.pack()
quick=tk.BooleanVar(value=True)
reserve=tk.StringVar(value='0')
ttk.Checkbutton(bar,text='單格快投（取消勾選改用基底辨識）',variable=quick).pack(side='left')
ttk.Label(bar,text='略過背包前幾格').pack(side='left')
ttk.Spinbox(bar,from_=0,to=59,width=4,textvariable=reserve).pack(side='left',padx=5)
for caption,cmd in [('校準空台',calibrate),('停止',lambda:handle('stop'))]:
    ttk.Button(bar,text=caption,command=cmd).pack(side='left')
tree=ttk.Treeview(root,columns=('n','base','size','pos'),show='headings',selectmode='none',height=11)
for key,name,width in zip(tree['columns'],['組別','基底','寬 × 高','背包位置（欄，列）'],[60,225,85,265]):
    tree.heading(key,text=name);tree.column(key,width=width)
tree.pack(fill='both',expand=True)
console=tk.Text(root,height=6,width=85);console.pack(fill='both')
console.insert('end','打開空鑄匠台及背包，已內建 1920×1080 座標，無須手動校準。原料依欄向下掃描。')
console.insert('end','執行位置 ｜ '+str(pathlib.Path(__file__).resolve()))
poll();root.mainloop()
