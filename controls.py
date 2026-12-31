import ctypes as c, json,pathlib,time
from flaskkeys import names
names.update({1:'左鍵',2:'右鍵',5:'滑鼠 4',6:'滑鼠 5'})
path=pathlib.Path(__file__).with_name('controls.json')
groups={
'助手':{'stop':('全停',121),'store':('存倉',114),'craft':('兩段式通貨',117),'take':('反白取出',123),'confirm':('確認執行',115),'test':('取色測試',119),'auto':('喝藥開關',120),'fast':('按住快點',6),'slow':('按住慢點',5),'right':('按住右擊',2)},
'校準':{'pos'+str(i):(n,1000+48+i) for i,n in enumerate(['血線','血底','魔線','魔底','背包首格','背包末格','倉庫首格','倉庫末格','通貨位置'],1)},
'商店':{'first':('左上格',118),'end':('右下格',119),'scan':('掃描',120),'apply':('改價',122)},
'製作':{'forge':('重鑄自動獻祭',112),'mark':('標記',118),'dry':('流程試掃',116),'run':('執行確認',113)}}
rates={
'助手':[('storewait','存倉點後',30),('takewait','取出點後',40),('currency','取通貨後',90),('item','點物品後',160),('move','移動後',18),('ctrl','Ctrl 按下後',10)],
'連點':[('fastms','快速週期',100),('slowms','慢速週期',300),('rightms','右擊週期',300),('hold','點擊按住時間',15)],
'商店':[('base','操作間隔',25),('copy','複製',115),('hover','懸停',140),('select','選取',60),('menu','開啟價格欄',350),('before','輸入前',70),('type','每字間隔',50),('after','輸入後',120),('settle','提交後',650)],
'製作':[('sacrifice','獻祭等待',1000),('forgegap','重鑄投入間隔',50),('pause','操作間隔',35),('travel','移動後',90),('get','複製',140),('look','懸停',110),('paste','貼上',120),('digit','每字間隔',60)]}
default={k:v for g in groups.values() for k,(_,v) in g.items()}
default.update({k:v for g in rates.values() for k,_,v in g})
triggers=['fast','slow','right']
for k,v in zip(triggers,[1,1,2]):default[k+'out']=v
default.update(hp=1600,mp=1600,color=30,press=50,pad=85)
default.update(hud_enabled=True,hud_alpha=84,hud_size=18)
default['take_preview']=True
default['store_shift']=False
cfg=default.copy()
def take_mode():
    return title('store')+' 存倉、'+title('craft')+' 通貨、'+title('take')+' 反白取出 ｜ '+('截圖後直接執行' if cfg.get('take_preview') is False else '預覽後按 '+title('confirm')+' 確認')
def reload():
    if path.exists():cfg.update(json.loads(path.read_text()))
reload()
def ms(k):return cfg[k]/1000
def text(v):return ('Ctrl+Alt+' if v>=1000 else '')+names[v%1000]
def title(k):return text(cfg[k])
def held(k,down):
    v=cfg[k]
    return bool(down(v%1000) and (v<1000 or down(17) and down(18)))
def validate(d):
    for g in [('助手','校準','製作'),('商店',)]:
        seen={}
        for k in ['stop']+[k for a in g for k in groups[a] if k!='stop']:
            v=d[k]
            if v in seen:raise ValueError('重複按鍵 '+text(v))
            seen[v]=k
    for k in triggers:
        if d[k+'out'] in [d[t] for t in groups['助手'] if t not in triggers] + [d[t] for t in (*groups['校準'],*groups['製作'])]:
            raise ValueError('連點輸出不可觸發助手功能')
    for k in ['pad','press','pause','base','digit','type']:
        if d[k]>500:raise ValueError('按住、操作及單字間隔上限 500 ms')
    for rows in rates.values():
        for k,n,_ in rows:
            if not 1<=d[k]<=60000:raise ValueError(n+' 超出範圍')
    if min(d[t+'ms'] for t in triggers)<=d['hold']:raise ValueError('連點週期須大於按住時間')
def editor(root):
    import tkinter as tk
    from tkinter import ttk,messagebox
    win=tk.Toplevel(root);win.title('基礎設定  /  點按鍵後直接錄入');win.grab_set()
    d=cfg.copy();buttons={};inputs={};capture=[None]
    note=tk.StringVar(value='按 Esc 取消錄入。速度單位為毫秒，100 ms 約每秒 10 次。')
    ttk.Label(win,textvariable=note,padding=10).pack()
    profile_row=ttk.Frame(win);profile_row.pack(fill="x",pady=5)
    book=ttk.Notebook(win);book.pack(fill='both',expand=True)
    def down(v):return bool(c.windll.user32.GetAsyncKeyState(v)&32768)
    def arm(k):
        capture[0]=(k,{v for v in names if down(v)},time.monotonic()+12)
        note.set('請按單鍵或 Ctrl+Alt+單鍵，Esc 取消')
    def poll():
        if not win.winfo_exists():return
        if capture[0]:
            k,old,end=capture[0];now={v for v in names if down(v)}
            if down(27) or time.monotonic()>end:
                note.set('取消錄入');capture[0]=None
            elif now-old:
                v=min(now-old);capture[0]=None
                if v in (1,2) and k not in triggers and not k.endswith('out'):note.set('左右鍵僅供連點設定')
                elif k.endswith('out') and v not in (1,2,4,5,6):note.set('請選滑鼠按鈕作為輸出')
                else:
                    d[k]=v+(1000 if down(17) and down(18) and k not in triggers and not k.endswith('out') and k!='stop' else 0)
                    buttons[k].config(text=text(d[k]));note.set('已錄入 '+text(d[k])+'，請儲存')
            else:capture[0]=(k,now,end)
        win.after(16,poll)
    for g in ['助手','連點','校準','商店','製作']:
        page=ttk.Frame(book,padding=10);book.add(page,text=g)
        keys={k:n for k,(n,v) in groups.get(g,{}).items() if k not in triggers}
        if g=='校準':keys={k:n for k,n in keys.items() if k not in ('pos1','pos2','pos3','pos4')}
        if g=='連點':
            for k in triggers:
                n=groups['助手'][k][0];keys[k]=n+' 觸發';keys[k+'out']=n+' 輸出'
        for i,(k,n) in enumerate(keys.items()):
            ttk.Label(page,text=n).grid(row=i,column=0,sticky='w')
            b=ttk.Button(page,text=text(d[k]),width=19,command=lambda k=k:arm(k));b.grid(row=i,column=1,pady=3);buttons[k]=b
        for i,(k,n,v) in enumerate(rates.get(g,[])):
            ttk.Label(page,text=n).grid(row=i,column=2,padx=12,pady=5)
            z=tk.StringVar(value=str(d[k]));inputs[k]=z;ttk.Entry(page,textvariable=z,width=9).grid(row=i,column=3)
        if g=='助手':
            preview=tk.BooleanVar(master=win,value=d.get('take_preview') is not False)
            ttk.Checkbutton(page,text='存倉、使用通貨與反白取出前顯示截圖，按確認鍵後才執行',variable=preview).grid(row=12,column=0,columnspan=4,sticky='w',pady=(10,3))
            ttk.Label(page,text='取消勾選後，存倉和取出直接執行，通貨在第二次按鍵時執行。').grid(row=13,column=0,columnspan=4,sticky='w')
            shift=tk.BooleanVar(master=win,value=d.get('store_shift') is True)
            ttk.Checkbutton(page,text='存倉時按住 Shift（Ctrl + Shift，指定目前倉庫頁）',variable=shift).grid(row=14,column=0,columnspan=4,sticky='w',pady=(10,3))
        if g=='製作':ttk.Label(page,text='每次點擊後等待時間在主畫面的「等待 ms」設定。').grid(row=10,column=0,columnspan=4)
    page=ttk.Frame(book,padding=16);book.add(page,text='浮水印')
    enabled=tk.BooleanVar(master=win,value=d.get('hud_enabled',True))
    ttk.Checkbutton(page,text='開啟浮水印',variable=enabled).grid(row=0,columnspan=2,sticky='w',pady=8)
    for i,(key,title,lo,hi) in enumerate([('hud_alpha','不透明度 %',15,100),('hud_size','字體大小 px',12,26)]):
        ttk.Label(page,text=title).grid(row=i+1,column=0,pady=9)
        inputs[key]=tk.StringVar(value=str(d[key]))
        ttk.Spinbox(page,from_=lo,to=hi,textvariable=inputs[key],width=8).grid(row=i+1,column=1)
    ttk.Label(page,text='遊戲左上角持續顯示最新狀態，儲存後生效。').grid(row=3,columnspan=3)
    import hud
    test_hud=ttk.Button(page,text='測試浮水印（5 秒）',command=lambda:hud.preview(inputs['hud_size'].get(),inputs['hud_alpha'].get()))
    test_hud.grid(row=4,columnspan=3,pady=12)
    def toggle_test(*_):
        test_hud.configure(state='normal' if enabled.get() else 'disabled')
    enabled.trace_add('write',toggle_test)
    toggle_test()
    import profiles,copy
    import POE2_Helper as helper
    pending=None
    def collect():
            d.update({k:int(z.get()) for k,z in inputs.items()});validate(d)
            if not 15<=d['hud_alpha']<=100 or not 12<=d['hud_size']<=26:raise ValueError('不透明度 15–100，字體 12–26')
            d['take_preview']=preview.get()
            d['store_shift']=shift.get()
            d['hud_enabled']=enabled.get()
            return d
    def snapshot():
        return dict(controls=collect(),potion=pending if pending is not None else helper.profile_snapshot())
    def restore(data):
        nonlocal pending
        candidate={**default,**data['controls']}
        validate(candidate)
        for k in buttons:text(candidate[k])
        helper.verify_profile(data['potion'])
        pending=copy.deepcopy(data['potion'])
        d.update(candidate)
        preview.set(d['take_preview']);shift.set(d['store_shift']);enabled.set(d['hud_enabled'])
        for k,b in buttons.items():b.config(text=text(d[k]))
        for k,z in inputs.items():z.set(str(d[k]))
        note.set('角色設定已載入，請按「儲存並套用」生效。')
    profiles.bar(profile_row,profiles.BASIC,snapshot,restore,lambda:capture[0] is not None)
    def save():
        if capture[0]:return
        try:
            collect()
            if pending is not None:helper.restore_profile(pending)
            path.write_text(json.dumps(d));cfg.update(d);win.destroy()
        except ValueError as e:messagebox.showerror('無法儲存',str(e),parent=win)
    def reset():
        nonlocal pending
        pending=None
        d.update(default);preview.set(True);shift.set(False);enabled.set(True)
        for k,b in buttons.items():b.config(text=text(d[k]))
        for k,z in inputs.items():z.set(str(d[k]))
    ttk.Button(win,text='儲存並套用',command=save).pack(side='right',pady=8)
    ttk.Button(win,text='還原預設',command=reset).pack(side='left')
    poll();root.wait_window(win)
