from pathlib import Path
from tkinter import font

def apply(root):
    root.iconbitmap(default=str(Path(__file__).with_name('Mirror.ico')))
    for key in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont','TkFixedFont'):
        face=font.nametofont(key,root=root)
        face.configure(size=max(11,face.cget('size')))
    root.option_add('*TCombobox*Listbox.font','TkTextFont')
    from tkinter import ttk
    s=ttk.Style(root)
    s.theme_use('clam')
    bg='#292b32'
    panel='#34363e'
    dark='#1c1d23'
    text='#f4f5fa'
    accent='#6572fa'
    root.configure(bg=bg)
    root.option_add('*TCombobox*Listbox.background',dark)
    root.option_add('*TCombobox*Listbox.foreground',text)
    root.option_add('*TCombobox*Listbox.selectBackground',accent)
    s.configure('.',background=bg,foreground=text,fieldbackground=dark,
        bordercolor='#454853',lightcolor=bg,darkcolor=bg,arrowcolor=text,
        selectbackground=accent,selectforeground='white',insertcolor=text)
    s.configure('Treeview',background=dark,rowheight=32)
    s.map('Treeview',background=[('selected','#444d9b')],foreground=[('selected','white')])
    for key in ('TEntry','TCombobox','TSpinbox'):
        s.configure(key,padding=5,background=panel)
        s.map(key,fieldbackground=[('disabled',bg),('readonly',dark),('!disabled',dark)],
            foreground=[('disabled','#9397a6'),('!disabled',text)],
            bordercolor=[('focus',accent)],background=[('active','#494d5c')])
    for key,color,hover in [('TButton','#40434f','#535766'),('Run.TButton','#5663df',accent),
            ('Stop.TButton','#753641','#994653'),('Nav.TButton',dark,panel),('Current.TButton','#393e62','#454c76')]:
        s.configure(key,background=color,borderwidth=0,relief='flat',padding=(8,6),
            lightcolor=color,darkcolor=color,foreground=text)
        s.map(key,background=[('pressed','#4955c8'),('active',hover)],foreground=[('disabled','#9699a4'),('!disabled',text)])
    for key in ('Nav.TButton','Current.TButton'):
        s.configure(key,anchor='w',padding=(16,13))
    for key in ('TCheckbutton','TRadiobutton','TNotebook.Tab','Treeview.Heading'):
        s.map(key,background=[('active','#464a58'),('selected','#393e62')],foreground=[('!disabled',text)])
    s.configure('TNotebook.Tab',padding=(12,6))
    for key in ('Vertical.TScrollbar','Horizontal.TScrollbar'):
        s.configure(key,troughcolor=dark,background='#535766')
        s.map(key,background=[('active',accent)])
    s.configure('Column.TLabel',background=panel,foreground='#cbd0e0',padding=7)
