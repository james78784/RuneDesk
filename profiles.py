import json,os,re,tempfile
from pathlib import Path
from tkinter import ttk,messagebox
ROOT=Path(__file__).resolve().parent
BASIC='組成式設定'
FLOW='工作台設定'

def folder(kind):
    if kind not in (BASIC,FLOW):raise ValueError('未知的設定類型')
    dest=ROOT/kind
    dest.mkdir(exist_ok=True)
    return dest

def target(kind,name):
    name=name.strip()
    if not 1<=len(name)<=60 or re.search(r'[<>:"/\\|?*\x00-\x1f]',name) or name.endswith('.') or re.fullmatch(r'CON|NUL|AUX|PRN|COM\d|LPT\d',name.split('.')[0].strip(),re.I):
        raise ValueError('請輸入有效的設定檔名稱，最長 60 字。')
    return folder(kind)/(name+'.json')

def write(path,data):
    raw=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(raw.encode())
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def read(path,kind):
    obj=json.loads(path.read_text(encoding='utf-8-sig'))
    if obj['kind']!=kind or obj['version']!=1 or not isinstance(obj['data'],dict):raise ValueError('設定檔格式不符')
    return obj['data']

def bar(parent,kind,snapshot,restore,blocked=lambda:False):
    frame=ttk.Frame(parent)
    frame.pack(side='left',padx=6)
    ttk.Label(frame,text='角色設定檔' if kind==BASIC else '工作台設定檔').pack(side='left',padx=5)
    box=ttk.Combobox(frame,width=17)
    box.pack(side='left')
    def refresh():
        box.configure(values=sorted(p.stem for p in folder(kind).glob('*.json')))
    def handle(action):
        try:
            if blocked():raise ValueError('請先結束目前的操作')
            refresh()
            if action=='更新清單':return
            path=target(kind,box.get())
            if action=='儲存設定':
                if path.exists() and not messagebox.askyesno('覆蓋設定',f'覆蓋「{path.stem}」？',parent=parent):return
                write(path,dict(kind=kind,version=1,data=snapshot()))
                box.set(path.stem)
                messagebox.showinfo('設定檔',f'已儲存「{path.stem}」',parent=parent)
            elif action=='載入設定':
                data=read(path,kind)
                if not messagebox.askyesno('載入設定',f'載入「{path.stem}」會取代目前未儲存的修改。確定繼續？',parent=parent):return
                restore(data)
            elif messagebox.askyesno('刪除設定',f'刪除「{path.stem}」？目前畫面仍會保留。',parent=parent):
                path.unlink()
                box.set('')
            refresh()
        except Exception as e:messagebox.showerror('設定檔',str(e),parent=parent)
    for a in ['更新清單','載入設定','儲存設定','刪除設定']:
        ttk.Button(frame,text='↻' if a=='更新清單' else a,width=3 if a=='更新清單' else 8,command=lambda a=a:handle(a)).pack(side='left',padx=2)
    refresh()
