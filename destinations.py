from tkinter import ttk
import tkinter as tk
AFF='相容性倉庫頁'
def order(value):
    return list(value) if isinstance(value,list) else [value] if value else []
def toggle(seq,name):
    if name in seq:seq.remove(name)
    else:seq.append(name)
def options(pages):
    return [p['name'] for p in pages if p['type'] in ('小倉','大倉')]+[AFF]
class Picker(ttk.Button):
    def __init__(self,parent,value,changed):
        super().__init__(parent,width=18,command=self.choose)
        self.value=order(value)
        self.changed=changed
        self.render()
    def get(self):return self.value.copy()
    def render(self):
        label=' → '.join(self.value)
        self.configure(text=(label if len(label)<16 else f'{len(self.value)} 頁 · '+label[:10]+'…') if label else '選擇存入順序 ▾')
    def choose(self):
        import catalog
        names=options(catalog.load()['pages']['倉庫'])
        seq=[n for n in self.value if n in names]
        win=tk.Toplevel(self);win.title('存入目標倉庫');win.transient(self.winfo_toplevel());win.grab_set()
        ttk.Label(win,text='依點選順序存入，取消後自動重新編號。',padding=10).pack()
        area=ttk.Frame(win);area.pack(fill='both',expand=True)
        cv=tk.Canvas(area,width=450,height=min(400,40*((len(names)+1)//2)),highlightthickness=0)
        scroll=ttk.Scrollbar(area,command=cv.yview);scroll.pack(side='right',fill='y')
        cv.configure(yscrollcommand=scroll.set);cv.pack(fill='both',expand=True)
        body=ttk.Frame(cv);cv.create_window((0,0),window=body,anchor='nw')
        body.bind('<Configure>',lambda e:cv.configure(scrollregion=cv.bbox('all')))
        buttons={}
        status=tk.StringVar()
        def draw():
            for n,b in buttons.items():
                b.config(text=str(seq.index(n)+1) if n in seq else '',bg='#176855' if n in seq else '#e4e8ec')
            status.set(' → '.join(seq) or '未選擇')
        def flip(n):toggle(seq,n);draw()
        for i,name in enumerate(names):
            row=ttk.Frame(body);row.grid(row=i//2,column=i%2,sticky='w',padx=10,pady=3)
            b=tk.Button(row,width=3,fg='white',command=lambda n=name:flip(n))
            b.pack(side='left');buttons[name]=b
            label=ttk.Label(row,text=name,width=20,padding=5);label.pack(side='left')
            label.bind('<Button-1>',lambda e,n=name:flip(n))
        ttk.Label(win,textvariable=status,wraplength=430,padding=8).pack(anchor='w')
        ttk.Label(win,text='相容性倉庫頁由遊戲分流。存入失敗會退回餘件並停止。',padding=8).pack()
        def accept():
            self.value=seq;self.render();self.changed();win.destroy()
        ttk.Button(win,text='套用',command=accept).pack(side='right',padx=8,pady=8)
        ttk.Button(win,text='取消',command=win.destroy).pack(side='right')
        ttk.Button(win,text='清空',command=lambda:(seq.clear(),draw())).pack(side='left',padx=8)
        draw()
