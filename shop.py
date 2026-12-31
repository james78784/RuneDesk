import hud,navigate
import shot_cache
import policy
import price_input
import footprint
import catalog as cat
from PIL import ImageGrab
import ctypes as c
c.windll.user32.SetProcessDPIAware()
import tkinter as t
from tkinter import ttk,messagebox
import pyautogui as a, pyperclip as cb, time, psutil, win32gui as win, win32process, threading,queue,os,json
from pricing import quote
import controls as ctl
a.PAUSE=ctl.ms('base')
actions={120:'scan',121:'stop',122:'apply'}
u=c.windll.user32
def held(v):return bool(u.GetAsyncKeyState(v)&32768)
def game():
    h=win.GetForegroundWindow()
    if not psutil.Process(win32process.GetWindowThreadProcessId(h)[1]).name().lower().startswith('pathofexile'):
        raise ValueError('請切回 POE2 商店頁')
    return h,win.GetWindowRect(h)
root=t.Tk();root.title('POE2   商店降價  |  試用版')
hud.start(root)
import desktop_style
desktop_style.apply(root)
bar=ttk.Frame(root,padding=10);bar.pack()
def entry(name,v):
    ttk.Label(bar,text=name).pack(side='left')
    e=ttk.Entry(bar,width=6);e.insert(0,v);e.pack(side='left',padx=6);return e
pct=entry('降幅 %','10')
catalog=cat.load()
pages=catalog['pages']['商店']
minus=t.BooleanVar();merge=t.BooleanVar(value=True)
full=t.BooleanVar();fast=t.BooleanVar(value=True)
ttk.Checkbutton(bar,text='取整後不變時減 1（最低 1）',variable=minus).pack(side='left')
ttk.Checkbutton(bar,text='跨格只讀一次',variable=merge).pack(side='left')
ttk.Checkbutton(bar,text='全格掃描',variable=full).pack(side='left')
ttk.Checkbutton(bar,text='加速讀取',variable=fast).pack(side='left')
ttk.Label(root,text='   '.join(ctl.title(k)+' '+n for k,n in zip(actions.values(),['掃完自動改普通頁','停止','套用已核准高價頁']))).pack()
msg=ttk.Label(root,text='勾選商店分頁後，按掃描熱鍵自動切換遊戲。' if pages else '請先在主畫面讀取商店並逐頁核對。',padding=8);msg.pack();hud.watch(msg)
selectors=[]
cv=t.Canvas(root,height=95);scroll=ttk.Scrollbar(root,command=cv.yview);cv.configure(yscrollcommand=scroll.set)
cv.pack(fill='x');inside=ttk.Frame(cv);cv.create_window((0,0),window=inside,anchor='nw')
inside.bind('<Configure>',lambda e:cv.configure(scrollregion=cv.bbox('all')))
cv.bind_all('<MouseWheel>',lambda e:cv.yview_scroll(-int(e.delta/120),'units') if e.widget==cv or e.widget.master==inside else None)
def badge(page):
    return {None:'[未設定] ',True:'[高價] ',False:'[自動] '}[page.get('protected')]
ttk.Label(root,text='[自動] 掃完直接改價，可能立即成交。 [高價] 等待核准。回主畫面「商店倉庫」設定。',foreground='#ffab9e').pack()
for idx,page in enumerate(pages):
    flag=t.BooleanVar(value=page.get('use',False));selectors.append(flag)
    ttk.Checkbutton(inside,text=badge(page)+page['name'],variable=flag,width=20).grid(row=idx//5,column=idx%5)
tree=ttk.Treeview(root,columns=list('abcdef'),show='headings',height=15)
for k,name,width in zip('abcdef',['商店頁 ｜ 欄 / 列','物品','原價','新價','幣別','狀態'],[180,210,65,65,95,150]):
    tree.heading(k,text=name);tree.column(k,width=width)
ys=ttk.Scrollbar(root,command=tree.yview);tree.configure(yscrollcommand=ys.set)
ys.pack(side='right',fill='y')
tree.pack(fill='both',expand=True)
ttk.Label(root,text='以 Ctrl 或 Shift 選取要改價的列。估＝基底或類別推估，請核對後再套用。').pack()
events=queue.Queue();stop=threading.Event();busy=False
data={};armed=[];session=None;prev=set()
def guard(g):
    if stop.is_set() or ctl.held('stop',held) or win.GetForegroundWindow()!=g[0] or win.GetWindowRect(g[0])!=g[1] or any(held(v) for v in [16,17,18,1,2]):
        raise RuntimeError('停止，請檢查遊戲介面')
def wait(g,sec):
    if stop.wait(sec):raise RuntimeError('停止')
    guard(g)
def copy(g,quick=False):
    if quick:
        guard(g);cb.copy('');a.hotkey('ctrl','c',_pause=False)
        until=time.monotonic()+ctl.ms('copy')
        while time.monotonic()<until:
            wait(g,.008);text=cb.paste().strip().replace('\r','')
            if text:return text
        return ''
    cb.copy('');guard(g);a.hotkey('ctrl','c');wait(g,ctl.ms('copy'))
    return cb.paste().strip().replace('\r','')
def read(g,pos,quick=False):
    guard(g);a.moveTo(*pos,_pause=not quick);wait(g,min(.055,ctl.ms('hover')) if quick else ctl.ms('hover'))
    if tuple(a.position())!=pos:raise RuntimeError('滑鼠位置變動')
    result=copy(g,quick)
    return read(g,pos) if quick and not result else result
def worker(g,selected,p,apply,whole,quick,reduce_one,combine):
    try:
        start=time.monotonic();count=0;skipped=0;covered=0
        sizes=footprint.load() if combine else {}
        for page,items in selected:
          hud.post(('改價中 ｜ ' if apply else '掃描商店中 ｜ ')+page['name'])
          cat.switch(catalog,'商店',page,lambda:guard(g))
          name=page['name']
          if not apply:
            jobs=cat.occupied(ImageGrab.grab(),catalog,allcells=whole,preview=shot_cache.shot('shop',page['idx']+1))
            skipped+=144-len(jobs)
            mask=footprint.Coverage(jobs,sizes)
            cells={pos:(x,y) for x,y,pos in jobs}
            items=[(f'{name} ｜ {x}/{y}',pos,None) for x,y,pos in jobs]
          if not items:
            events.put(('msg',name+' ｜ 空頁，略過'))
            continue
          for i,pos,orig in items:
            if not apply and cells[pos] in mask.used:
                covered+=1;continue
            count+=1
            if apply:
                guard(g);a.moveTo(catalog["box"]["頁籤列"][2]+5,catalog["box"]["頁籤列"][1]-10);wait(g,.14);cat.verify(catalog,page)
            s=read(g,pos,quick and not apply);q=quote(s,p,reduce_one)
            if not apply:
                dim=mask.mark(*cells[pos],s)
                if dim and dim!=(1,1):i+=f" ({dim[0]}×{dim[1]}" + ("估)" if mask.estimated else ")")
                if q:events.put(('row',i,pos,s,q,page))
                events.put(('msg','掃描中 '+i))
                continue
            if s!=orig or not q or q[0]<=q[1]:
                events.put(('state',i,'已變動或未降，跳過'));continue
            if tuple(a.position())!=pos:raise RuntimeError('滑鼠位置變動')
            guard(g);a.rightClick();wait(g,ctl.ms('menu'))
            policy.check(pages,cat.load()['pages']['商店'])
            price_input.submit(q[0],q[1],a,cb,lambda:guard(g),lambda k:wait(g,ctl.ms(k)))
            after=read(g,pos)
            if after!=s.rsplit('~',1)[0]+'~'+s.rsplit('~',1)[1].replace(str(q[0]),str(q[1]),1):
                events.put(('state',i,'已送出，請核對'))
                raise RuntimeError('無法驗證新價，已停止')
            events.put(('state',i,'已核對'))
            with open('changes.jsonl','a',encoding='utf8') as out:
                print(json.dumps([time.time(),i,s.splitlines()[2],q],ensure_ascii=False),file=out)
        events.put(('msg','改價結束，請核對結果' if apply else f'完成 {len(selected)} 頁，讀取 {count} 格，空格 {skipped}，跨格略過 {covered}，耗時 {time.monotonic()-start:.1f} 秒'))
        if not apply:events.put(('scanned',))
    except Exception as ex:events.put(('error','已中止 '+str(ex)))
    finally:events.put(('done',))
def approve():
    global armed
    armed=[]
    if busy or not session:return
    ids=[i for i in tree.selection() if data[i][3].get("protected") is True and data[i][2][0]>data[i][2][1]]
    if not ids:msg.config(text='請選取有降幅的高價頁項目');return
    if messagebox.askyesno('核准改價',f'按掃描時降幅 {session[1]}% 修改 {len(ids)} 列，額外減一 {sum(data[i][2][1]!=quote(data[i][1],session[1])[1] for i in ids)} 列。可能立即成交，無法撤銷。已核對幣別、頁面和價格？'):
        armed=ids;msg.config(text='回到同一商店頁，按套用熱鍵開始或全停取消')
ttk.Button(root,text='核准選取的高價頁項目',command=approve).pack(pady=9)
def recalc(*args):
    global armed,session
    if busy or not session:return
    armed=[]
    for i,(pos,s,q,page) in data.items():
        if not page.get("protected"):continue
        new=quote(s,session[1],minus.get())
        data[i]=(pos,s,new,page)
        tree.set(i,'d',new[1])
        tree.set(i,'f','最低價保留' if new[0]==1 else '取整後不變' if new[0]==new[1] else '額外減 1' if new[1]!=quote(s,session[1])[1] else '待選取')
    sig=session[2]
    session=(session[0],session[1],(sig[0],minus.get(),*sig[2:]))
    msg.config(text='已重算，請重新核准。')
minus.trace_add('write',recalc)
def reset():
    global armed,session
    stop.set();armed=[];session=None
    if busy:msg.config(text='正在停止並重置');root.after(150,reset);return
    tree.delete(*tree.get_children());data.clear()
    for flag in selectors:flag.set(False)
    msg.config(text='已重置掃描及勾選，保留座標')
b=ttk.Frame(root);b.pack()
def assign():
    import pathlib
    if busy or not tree.selection():return msg.config(text='請先選一筆已掃描物品')
    raw=data[tree.selection()[0]][1]
    import re
    typ=re.split('[:：]',raw.splitlines()[0],maxsplit=1)[1].strip()
    dialog=t.Toplevel(root);dialog.title('設定物品尺寸');dialog.grab_set()
    ttk.Label(dialog,text=f'{typ} 全部套用此尺寸（寬 × 高），僅限固定尺寸種類').pack(padx=18,pady=8)
    size=ttk.Combobox(dialog,values=['1x1','1x2','1x3','1x4','2x1','2x2','2x3','3x2','2x4','3x1','4x1'],state='readonly')
    size.set('x'.join(map(str,footprint.load().get(typ.casefold(),(1,1)))));size.pack()
    def update():
        path=pathlib.Path(footprint.__file__).with_name('sizes.json')
        groups=json.loads(path.read_text(encoding='utf-8-sig'))
        groups={k:[n for n in v if n.casefold()!=typ.casefold()] for k,v in groups.items()}
        groups.setdefault(size.get(),[]).append(typ)
        path.write_text(json.dumps(groups,ensure_ascii=False,indent=2),encoding='utf8')
        dialog.destroy();reset();msg.config(text='尺寸已儲存，請重新選頁掃描')
    ttk.Button(dialog,text='儲存並清空掃描',command=update).pack(pady=12)
ttk.Button(b,text='設定選取種類尺寸',command=assign).pack(side='left')
ttk.Button(b,text='重置掃描',command=reset).pack(side='left')
ttk.Button(b,text='勾選全部頁',command=lambda:[flag.set(True) for flag in selectors]).pack(side='left')
ttk.Button(b,text='選取全部高價頁結果',command=lambda:tree.selection_set([i for i in tree.get_children() if data[i][3].get('protected')])).pack(side='left')
def handle(v):
    global armed,busy,session
    if v==121:
        stop.set();armed=[];session=None;msg.config(text='已取消');return
    if busy:return
    selected=[r for r,z in zip(pages,selectors) if z.get()]
    if not selected:raise ValueError('請先勾選商店頁')
    if any(r.get('protected') is None for r in selected):raise ValueError('請先到主畫面商店倉庫勾選高價頁並儲存，未設定不執行')
    policy.check(pages,cat.load()['pages']['商店'])
    cat.checkpages(selected)
    signature=(tuple(r['idx'] for r in selected),minus.get(),merge.get(),full.get())
    p=pct.get().strip();quote('',p)
    if v!=120 and not armed:raise ValueError('請先核准高價頁')
    if not navigate.owned():game()
    stop.clear()
    navigate.enter('商店',stop)
    g=game()
    if v==120:
        armed=[];session=None;data.clear();tree.delete(*tree.get_children())
        jobs=[(r,None) for r in selected];session=(g,p,signature)
    else:
        if not armed or session!=(g,p,signature):raise ValueError('請重新核對分頁及降幅')
        jobs=policy.jobs(selected,data,True,set(armed))
        jobs=[j for j in jobs if j[1]];armed=[];session=None
    busy=True;stop.clear()
    threading.Thread(target=worker,args=(g,jobs,p,v==122,full.get(),fast.get(),minus.get(),merge.get()),daemon=True).start()
def finish_scan():
    if not session or stop.is_set():return False
    g,p,sig=session
    selected=[r for r,z in zip(pages,selectors) if z.get()]
    if game()!=g or pct.get().strip()!=p or sig!=(tuple(r['idx'] for r in selected),minus.get(),merge.get(),full.get()):
        raise RuntimeError('視窗或設定改變，取消自動改價')
    policy.check(pages,cat.load()['pages']['商店'])
    auto=policy.jobs(selected,data,False)
    if not auto:
        if not policy.jobs(selected,data,True):msg.config(text='掃描完成，沒有需要降價的物品')
        return False
    guard(g)
    msg.config(text=f'掃描完成，正在自動改價 {len(auto)} 個普通頁')
    threading.Thread(target=worker,args=(g,auto,p,True,False,False,minus.get(),False),daemon=True).start()
    return True
scanned=False
def poll():
    global prev,busy,session,scanned
    try:
        now={v for v in actions if ctl.held(actions[v],held)}
        new=now-prev;prev=now
        if new:handle(121 if 121 in new else min(new))
        while not events.empty():
            e=events.get()
            if e[0]=='scanned':scanned=True
            elif e[0]=='done':
                if scanned:
                    scanned=False
                    try:
                        if finish_scan():continue
                    except Exception as ex:
                        session=None;msg.config(text=str(ex))
                busy=False
                if session:
                    pending=sum(len(j) for _,j in policy.jobs(pages,data,True))
                    if not pending and not policy.jobs(pages,data,False):
                        msg.config(text='掃描完成，沒有需要降價的物品')
                    else:msg.config(text=f'普通頁處理完成。高價頁待核准 {pending} 列。請勿重按 F9，否則會再次降價。')
                if session and session[2][1]!=minus.get():recalc()
            elif e[0]=='error':session=None;msg.config(text=e[1])
            elif e[0]=='msg':msg.config(text=e[1]+f' ｜ {len(data)} 格')
            elif e[0]=='state':tree.set(e[1],'f',e[2])
            else:
                _,i,pos,s,q,page=e;data[i]=(pos,s,q,page)
                state='最低價保留' if q[0]==1 else '取整後不變' if q[0]==q[1] else '額外減 1' if session and q[1]!=quote(s,session[1])[1] else '待選取'
                if q[0]>q[1]:state=('待核准' if page['protected'] else '待自動改價')+(' 減一' if state=='額外減 1' else '')
                tree.insert('','end',iid=i,values=(i,s.splitlines()[2],*q,state))
    except Exception as ex:msg.config(text=str(ex))
    root.after(35,poll)
poll();root.mainloop()
