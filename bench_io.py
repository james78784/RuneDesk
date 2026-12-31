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
def held(v):return bool(ctypes.windll.user32.GetAsyncKeyState(v)&32768)
def game():
    h=win32gui.GetForegroundWindow()
    pid=win32process.GetWindowThreadProcessId(h)[1]
    if not psutil.Process(pid).name().lower().startswith('pathofexile') or win32gui.GetWindowRect(h)!=(0,0,1920,1080):
        raise ValueError('請切回主螢幕 1920×1080 POE2')
    return h
def grab():return ImageGrab.grab((0,0,1920,1080)).convert('RGB')
class IO:
    def __init__(self,cancel,log):
        self.cancel=cancel
        d=self.layout=json.loads((path if path.exists() else default_path).read_text(encoding='utf8'))
        self.g=game();self.pts=d['points'];self.output=self.pts[3]
        self.ref=np.asarray(d['ref']);self.seconds=ctl.ms('sacrifice')
        self.quick=True;self.skip=0;self.empty_verified=False
        self.cells={};self.log=log
    def guard(self):
        if self.cancel.is_set() or ctl.held('stop',held) or game()!=self.g or any(held(v) for v in [1,2,16,17,18,27]):
            raise ValueError('操作已取消，請核對台上物品')
    def wait(self,t):
        end=time.monotonic()+t
        while time.monotonic()<end:
            self.guard();time.sleep(.012)
        self.guard()
    def move(self,p):
        self.guard();a.moveTo(*p);self.wait(ctl.ms('move'))
        if math.dist(p,a.position())>3:raise ValueError('游標已移動')
    def read(self,pos):
        self.move(self.cells[pos]);self.wait(ctl.ms('look'))
        cb.copy('');a.hotkey('ctrl','c');self.wait(ctl.ms('get'))
        return cb.paste().strip()
    def expect(self,count,output):
        self.move((1020,750));self.wait(.13)
        until=time.monotonic()+3
        stable=0
        while True:
            self.guard()
            frame=grab()
            ok=matches(frame,self.layout,count,output)
            stable=stable+1 if ok else 0
            if stable>=2:
                self.last_frame=frame
                return
            if time.monotonic()>until:raise ValueError('鑄匠台格位不符或逾時，請核對台上物品，未重按獻祭')
            self.wait(.10)
    def check_positions(self,group):
        self.guard()
        if self.quick:return
        pts=[self.cells[m.pos] for m in group]
        if any(diff(patches(self.last_frame,pts),patches(self.initial,pts).astype(float))>.20):
            raise ValueError('背包原料位置畫面已變動，已停止')
    def transfer_three(self,points):
        u=ctypes.windll.user32
        def check():
            if self.cancel.is_set() or ctl.held('stop',held) or game()!=self.g or not held(17) or any(held(k) for k in (2,16,18,27)):
                raise ValueError('投入已停止，請核對台上物品')
        self.guard()
        try:
            a.keyDown('ctrl',_pause=False);time.sleep(max(.075,ctl.ms('ctrl')))
            due=time.monotonic()
            for p in points:
                check();u.SetCursorPos(*p)
                time.sleep(max(.009,due-time.monotonic()))
                check()
                if math.dist(p,a.position())>3:raise ValueError('游標已移動')
                due=time.monotonic()+ctl.ms('forgegap')
                try:
                    u.mouse_event(2,0,0,0,0);time.sleep(.010)
                finally:u.mouse_event(4,0,0,0,0)
        finally:a.keyUp('ctrl',_pause=False)
    def transfer(self,p):
        self.move(p)
        try:
            a.keyDown('ctrl');time.sleep(max(.075,ctl.ms('ctrl')))
            if self.cancel.is_set() or ctl.held('stop',held) or game()!=self.g or not held(17) or math.dist(p,a.position())>3:
                raise ValueError('停止移動物品')
            a.click()
        finally:a.keyUp('ctrl')
        self.wait(ctl.ms('storewait'))
    def sacrifice(self):
        if not matches(grab(),self.layout,3,False):raise ValueError('獻祭按鈕未亮或原料改變')
        self.move(self.pts[4]);self.guard();a.click()
    def scan(self):
        self.expect(0,False)
        d=catalog.defaults();frame=self.initial=self.last_frame
        geometry.grid(frame,'倉庫',d)
        if not d.get('bag_ok'):raise ValueError('無法確認背包格線')
        self.cells={(i,j):p for i,j,p in catalog.occupied(frame,d,'背包')}
        if self.quick:
            self.empty_verified=True
            return reforge.quick_groups(self.cells,self.skip)
        return reforge.snapshot(self.cells,self.read)
