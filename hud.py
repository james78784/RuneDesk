import os,sys,tempfile,subprocess,json,time
from pathlib import Path
def start(root):
    if os.environ.get('POE_HUD_FILE'):return
    path=Path(tempfile.gettempdir())/('poe-status-%s-%s'%(os.getpid(),time.time_ns()))
    os.environ['POE_HUD_FILE']=str(path)
    post('工作台已就緒')
    root.bind('<Destroy>',lambda ev:path.unlink(missing_ok=True) if ev.widget is root else None,add='+')
    root.after(50,lambda:attach(root,path))
def post(s):
    if not os.environ.get('POE_HUD_FILE'):return
    p=Path(os.environ['POE_HUD_FILE'])
    try:
        tmp=p.with_suffix('.'+str(os.getpid()))
        tmp.write_text(' '.join(str(s).split()),encoding='utf8')
        for _ in range(4):
            try:tmp.replace(p);break
            except PermissionError:time.sleep(.01)
    except OSError:pass
def watch(label):
    original=label.config
    def update(*args,**kwargs):
        original(*args,**kwargs)
        if 'text' in kwargs:post(kwargs['text'])
    label.config=update
_test=(0,18,84)
def preview(size,alpha):
    global _test
    try:_test=(time.monotonic()+5,int(size),int(alpha))
    except ValueError:_test=(time.monotonic()+5,18,84)

def attach(root,p):
    import psutil,tkinter as tk,win32gui as w,win32con as c,win32process,traceback
    import controls
    top=None
    last=None
    error=None
    def tick():
        global _test
        nonlocal top,last,error,label,h
        try:
            if not controls.cfg.get('hud_enabled',True):
                _test=(0,18,84)
                if top is not None and w.IsWindowVisible(h):w.ShowWindow(h,0)
                return
            until,size,opacity=_test
            if time.monotonic()<until:
                text='浮水印測試 ｜ 顯示正常'
            else:
                fg=w.GetForegroundWindow()
                pid=win32process.GetWindowThreadProcessId(fg)[1] if fg else 0
                try:game=pid and psutil.Process(pid).name().lower().startswith('pathofexile')
                except psutil.Error:game=fg and w.GetWindowText(fg).lower().startswith('path of exile')
                if not game:
                    if top is not None and w.IsWindowVisible(h):w.ShowWindow(h,0)
                    return
                text=p.read_text(encoding='utf8') if p.exists() else '工作台已就緒'
                try:
                    opts=controls.cfg
                    size=int(opts.get('hud_size',18))
                    opacity=int(opts.get('hud_alpha',84))
                except (OSError,ValueError,TypeError):size,opacity=18,84
            if top is None:
                top=tk.Toplevel(root)
                top.withdraw()
                top.overrideredirect(True)
                top.configure(bg='#60d7ce',padx=1,pady=1)
                label=tk.Label(top,bg='#10202c',padx=9,pady=2)
                label.pack()
                top.geometry('+6+4')
                top.attributes('-topmost',True)
                top.update_idletasks()
                h=w.GetParent(top.winfo_id()) or top.winfo_id()
                w.SetWindowLong(h,c.GWL_EXSTYLE,w.GetWindowLong(h,c.GWL_EXSTYLE)|0x080800a0)
                top.deiconify()
                top.update_idletasks()
                h=w.GetParent(top.winfo_id()) or top.winfo_id()
                w.SetWindowLong(h,c.GWL_EXSTYLE,w.GetWindowLong(h,c.GWL_EXSTYLE)|0x080800a0)
            if last!=(text,size,opacity):
                brief=text if len(text)<=32 else text[:16]+'…'+text[-14:]
                label.config(text=brief,font=('Microsoft JhengHei',-max(12,min(26,size)),'bold'),
                    fg='#ffc69e' if any(x in text for x in ('失敗','停止','中止','不符','未確認')) else '#eafffb')
                top.attributes('-alpha',max(15,min(100,opacity))/100)
                top.update_idletasks()
                last=text,size,opacity
            w.SetWindowPos(h,-1,6,4,top.winfo_reqwidth(),top.winfo_reqheight(),0x50)
        except Exception as exc:
            if error!=str(exc):
                error=str(exc)
                with Path(__file__).with_name('HUD.log').open('a',encoding='utf8') as f:traceback.print_exc(file=f)
            if top is not None:
                try:top.destroy()
                except tk.TclError:pass
            top=last=None
        finally:
            root.after(100,tick)
    label=h=None
    tick()
