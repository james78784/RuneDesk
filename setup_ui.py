import hud,navigate
import policy
import icons
import catalog as cat,controls as ctl
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk,ImageGrab
import pyautogui as a,threading,time,queue,ctypes
def panel(root,game,held,bank,batch,refresh,helper):
    d=cat.load();win=tk.Toplevel(root);win.title('倉庫助手');win.grab_set()
    book=ttk.Notebook(win);book.pack(fill='both',expand=True)
    for k,name in [('倉庫','一般倉庫'),('商店','商店倉庫')]:
        page=ttk.Frame(book);book.add(page,text=name)
        if k=='倉庫':
            line=ttk.Frame(page);line.pack(fill='x')
            ttk.Label(line,text='反白邊框亮度門檻').pack(side='left')
            def update(v):
                helper.limit.set(int(v));helper.save()
            scale=tk.Scale(line,from_=20,to=230,orient='horizontal',length=320)
            scale.set(helper.limit.get());scale.config(command=update);scale.pack(side='left')
        build(page,win,d,game,held,bank,batch,refresh,k,book)
    root.wait_window(win)
def build(page,win,d,game,held,bank,batch,refresh,initial,book):
    note=tk.StringVar(value='清除搜尋並釘選右側清單。自動讀取會切回遊戲。')
    running=False;events=queue.Queue();stop=threading.Event();pics=[];fields=[];last=set();kind=tk.StringVar(value=initial or '商店')
    def row():
        b=ttk.Frame(page,padding=3);b.pack(fill='x');return b
    def button(b,s,f):ttk.Button(b,text=s,command=f).pack(side='left',padx=3)
    def entry(b,n,v,width=7):
        ttk.Label(b,text=n).pack(side='left');z=ttk.Entry(b,width=width);z.insert(0,str(v));z.pack(side='left',padx=3);return z
    def store():
        d['threshold']=int(thr.get());d['delay']=int(delay.get())
        if not 1<=d['threshold']<=255 or not 150<=d['delay']<=5000:raise ValueError('亮度 1–255，等待 150–5000')
        cat.save(d)
    def safe(fn):
        try:fn()
        except Exception as e:note.set(str(e))
    b=row();thr=entry(b,'占用門檻',d['threshold']);delay=entry(b,'切頁等待 ms',d['delay'])
    button(b,'保存參數',lambda:safe(store))
    caption='一般倉庫' if initial=='倉庫' else '商店倉庫'
    ttk.Label(row(),text=caption+'  ｜  '+('請打開倉庫箱，顯示一般分頁清單' if initial=='倉庫' else '請與商人互動並打開「商店」，不要停在收益頁'),font=('Microsoft JhengHei',12,'bold')).pack(anchor='w')
    b=row()
    def start(learn):
        nonlocal running
        if running:return
        store();k=kind.get();limit=0
        book.tab(1-book.index('current'),state='disabled')
        running=True;stop.clear();note.set('正在自動切換遊戲，讀取中請勿移動。')
        def work():
            try:
                navigate.enter(k,stop)
                hud.post('偵測'+k+'分頁中')
                g=game()
                def guard():
                    if stop.is_set() or game()!=g or ctl.held('stop',held):raise ValueError('已中止')
                guard()
                import copy
                tmp=copy.deepcopy(d)
                rows=cat.detect(ImageGrab.grab(),tmp,k,limit)
                if stop.is_set():raise ValueError('已停止')
                events.put((k,rows,learn,tmp))
            except Exception as e:events.put(str(e))
        threading.Thread(target=work,daemon=True).start()
    button(b,'自動讀取'+caption,lambda:safe(lambda:start(False)))
    def currency_scan():
        nonlocal running
        if running:return
        name=source.get()
        pages=[p for p in d['pages']['倉庫'] if p['type']=='通貨' and p['name']==name]
        if len(pages)!=1:raise ValueError('請先儲存一般倉庫清單並選擇通貨頁')
        import copy,currencies
        tmp=copy.deepcopy(d);tmp['delay']=max(tmp['delay'],1000)
        book.tab(1-book.index('current'),state='disabled')
        running=True;stop.clear()
        note.set('自動切至 '+name+'，只偵測位置。')
        def work():
            try:
                navigate.enter('倉庫',stop)
                hud.post('偵測通貨位置中')
                g=game()
                if list(g[1:])!=[0,0,1920,1080]:raise ValueError('請使用 1920×1080 主螢幕')
                def guard():
                    if stop.is_set() or game()!=g or ctl.held('stop',held) or any(held(k) for k in (1,2,16,17,18)):raise ValueError('偵測取消')
                cat.switch(tmp,'倉庫',pages[0],guard)
                guard();a.moveTo(1020,750);time.sleep(.35);guard()
                frame=ImageGrab.grab().convert('RGB')
                slots=currencies.locate(frame)
                cat.verify(tmp,pages[0]);guard()
                events.put(('slots',name,slots,frame.crop((0,120,665,618))))
            except Exception as e:events.put(str(e))
        threading.Thread(target=work,daemon=True).start()
    def show_slots(name,slots,frame):
        from PIL import ImageDraw
        overlay=ImageDraw.Draw(frame)
        for x,y in slots.values():overlay.ellipse((x-4,y-124,x+4,y-116),fill='cyan',outline='black')
        popup=tk.Toplevel(win);popup.title(name+' ｜ 通貨固定格 34 處')
        photo=ImageTk.PhotoImage(frame)
        view=ttk.Label(popup,image=photo);view.image=photo;view.pack()
        desc=tk.StringVar(value='滑鼠移至青點查看通貨名稱。只保存位置，不保存數量。')
        ttk.Label(popup,textvariable=desc,padding=8).pack()
        def hover(e):
            key=min(slots,key=lambda k:(slots[k][0]-e.x)**2+(slots[k][1]-120-e.y)**2)
            x,y=slots[key]
            desc.set(f'{key}   ({x}, {y})' if abs(x-e.x)<28 and abs(y-e.y-120)<28 else '')
        view.bind('<Motion>',hover)
        popup.transient(win);popup.grab_set();popup.protocol('WM_DELETE_WINDOW',lambda:(popup.destroy(),win.grab_set()))
    if initial=='倉庫':
        bar=row();ttk.Label(bar,text='通貨頁').pack(side='left')
        source=ttk.Combobox(bar,width=18,state='readonly');source.pack(side='left')
        def sources():
            options=[p['name'] for p in d['pages']['倉庫'] if p['type']=='通貨']
            source.configure(values=options)
            source.set(bank.get() if bank.get() in options else options[0] if options else '')
        sources()
        button(bar,'偵測通貨位置',lambda:safe(currency_scan))
        button(bar,'檢查校準狀態',lambda:note.set('已校準 34 格' if len(d.get('currency_slots',{}).get(source.get(),{}))==34 else '尚未校準'))
    def clear():
        if not running and messagebox.askyesno('清除','清空本類分頁清單？',parent=win):d['pages'][kind.get()]=[];cat.save(d);draw()
    button(b,'重置本組清單',clear);button(b,'停止',stop.set)
    ttk.Label(row(),textvariable=note,foreground='#72e2bf').pack(anchor='w')
    cv=tk.Canvas(page,width=790,height=365);sc=ttk.Scrollbar(page,command=cv.yview);cv.configure(yscrollcommand=sc.set);sc.pack(side='right',fill='y');cv.pack(fill='both',expand=True)
    inner=ttk.Frame(cv);cv.create_window((0,0),window=inner,anchor='nw')
    inner.bind('<Configure>',lambda e:cv.configure(scrollregion=cv.bbox('all')))
    locks=[]
    if kind.get()=='商店':ttk.Label(row(),text='高價物倉庫頁需核准；未勾選的商店頁按 F9 掃完會直接降價。').pack(anchor='w')
    def draw():
        for w in inner.winfo_children():w.destroy()
        fields.clear();pics.clear();locks.clear()
        for i,p in enumerate(d['pages'][kind.get()]):
            pic=ImageTk.PhotoImage(cat.unpack(p['img']));pics.append(pic)
            ttk.Label(inner,image=pic,text=str(p["idx"]+1)+"  ",compound="right").grid(row=i,column=0,padx=6)
            n=tk.StringVar(value=p['name']);ty=tk.StringVar(value=p['type']);select=tk.BooleanVar(value=p.get('use',False))
            ttk.Entry(inner,textvariable=n,width=23).grid(row=i,column=1)
            ttk.Combobox(inner,textvariable=ty,values=['商店'] if kind.get()=='商店' else icons.types,state='readonly',width=10).grid(row=i,column=2)
            ttk.Checkbutton(inner,text='選用',variable=select).grid(row=i,column=3)
            ttk.Label(inner,text=('12×12' if p['type'] in ('小倉','商店') else '24×24' if p['type']=='大倉' else '專用頁' if p['type']!='待確認' else '請確認')+('  同圖比對' if p.get('matched') else f"  OCR {p['score']:.0%}")).grid(row=i,column=4)
            if kind.get()=='商店':
                flag=tk.BooleanVar(value=p.get('protected',False));locks.append(flag)
                ttk.Checkbutton(inner,text='高價物倉庫頁',variable=flag).grid(row=i,column=5)
            fields.append((p,n,ty,select))
    def commit():
        if running:return
        rows=[dict(p,name=n.get().strip(),type=ty.get(),use=sel.get()) for p,n,ty,sel in fields]
        if len({r['name'] for r in rows})!=len(rows) or any(not r['name'] for r in rows):raise ValueError('頁名不可重複或空白')
        if kind.get()=='商店':
            for p,flag in zip(rows,locks):p['protected']=flag.get()
        d['pages'][kind.get()]=rows;cat.save(d)
        if kind.get()=='倉庫':
            banks=[r['name'] for r in rows if r['type']=='通貨']
            if len(banks)==1:bank.set(banks[0])
            batch.set(','.join(r['name'] for r in rows if r.get('use') and r['type'] in ['小倉','大倉']))
            refresh()
            if initial=='倉庫':sources()
        note.set('清單已保存。重新開啟降價視窗可讀取新清單。')
    b=row();button(b,'儲存清單與選用項目',lambda:safe(commit));button(b,'關閉',win.destroy)
    def poll():
        nonlocal last,running
        if not win.winfo_exists():return
        now={k for k in ['first','end','stop'] if ctl.held(k,held)}
        if 'stop' in now:stop.set()
        last=now
        while not events.empty():
            e=events.get();running=False;book.tab(1-book.index('current'),state='normal')
            if stop.is_set():note.set('偵測取消');hud.post('偵測取消');continue
            if isinstance(e,str):note.set(e);hud.post('偵測中止 ｜ '+e)
            elif e[0]=='slots':
                _,name,slots,frame=e
                if stop.is_set():note.set('偵測取消');hud.post('偵測取消');continue
                d.setdefault('currency_slots',{})[name]=slots
                cat.save(d);bank.set(name)
                note.set(f'{name} 已儲存 {len(slots)} 格，已選為工作台通貨來源。')
                hud.post('通貨位置偵測完成')
                show_slots(name,slots,frame)
            else:
                k,rows,learn,tmp=e
                hud.post(f'{k}偵測完成 · {len(rows)} 頁')
                if k=='商店':policy.inherit(d['pages'][k],rows)
                d.update(tmp);kind.set(k);d['pages'][k]=rows;cat.save(d);draw()
                if k=='倉庫':sources();refresh()
                note.set(f"{k} {len(rows)} 頁 ｜ 背包 "+('12×5' if d.get('bag_ok') else '未確認')+' ｜ 請核對類別、勾選並儲存。')
        win.after(35,poll)
    win.bind('<Destroy>',lambda e:stop.set() if e.widget==win else None,add='+')
    draw();poll()
