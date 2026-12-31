import time,os
from pathlib import Path
import numpy as np
import hud
from PIL import ImageGrab
with np.load(Path(__file__).with_name('labels.npz')) as data:
    refs=dict(data)
def find(im,key):
    import cv2
    ref=refs[key]
    h,w=ref.shape
    x,y,X,Y={
        'bank':(275,45,390,92),'shop':(275,45,390,92),'bench':(555,150,705,213),
        'shop_list':(625,124,660,158),'tab':(200,88,288,127),'bag':(1520,46,1660,94),'talk':(730,450,1040,590),
        'manage':(940,500,1320,745)
    }.get(key,(120,80,1720,900))
    score=cv2.matchTemplate(im[y:Y,x:X],ref,cv2.TM_CCOEFF_NORMED)
    _,best,_,(i,j)=cv2.minMaxLoc(score)
    if best<(.83 if key in ('stash','angie','forge') else .86):return None
    score[max(0,j-h//2):j+h//2,max(0,i-w//2):i+w//2]=0
    if score.max()>best-.10:return None
    return x+i+w//2,y+j+h//2
def panel(im):
    if find(im,'bag'):
        for k in ('bank','shop','bench'):
            if find(im,k):return k
        return 'unknown'
    if find(im,'talk') and find(im,'manage'):return 'talk'
    return 'world'
def focus():
    import win32gui as w,win32process as proc,psutil
    wins=[]
    def collect(h,_):
        if not w.IsWindowVisible(h) or not w.GetWindowText(h):return
        try:
            if psutil.Process(proc.GetWindowThreadProcessId(h)[1]).name().lower().startswith('pathofexile'):wins.append(h)
        except psutil.Error:pass
    w.EnumWindows(collect,None)
    h=w.GetForegroundWindow()
    if h not in wins:
        if len(wins)!=1:raise ValueError('找不到唯一的 POE2 視窗')
        h=wins[0]
        if w.IsIconic(h):w.ShowWindow(h,9)
        try:w.SetForegroundWindow(h)
        except Exception:pass
    for _ in range(24):
        if w.GetForegroundWindow()==h and w.GetWindowRect(h)==(0,0,1920,1080):return h
        time.sleep(.05)
    raise ValueError('無法切換到主螢幕 1920×1080 POE2')
def owned():
    import win32gui as w,win32process as p
    fg=w.GetForegroundWindow()
    return bool(fg and p.GetWindowThreadProcessId(fg)[1]==os.getpid())
def enter(kind,cancel=None):
    import pyautogui as a,win32gui as w,ctypes,controls
    hud.post('切換遊戲中')
    h=focus()
    def held(v):return ctypes.windll.user32.GetAsyncKeyState(v)&32768
    def guard():
        if (cancel and cancel.is_set()) or controls.held('stop',held):raise ValueError('已取消')
        if w.GetForegroundWindow()!=h or w.GetWindowRect(h)!=(0,0,1920,1080):raise ValueError('遊戲視窗已變動')
        if any(map(held,(1,2,16,17,18))):raise ValueError('請放開滑鼠與組合鍵')
    def frame():
        guard()
        return np.asarray(ImageGrab.grab().convert('L'))
    def pause(ticks):
        for _ in range(ticks):
            guard();time.sleep(.1)
        guard()
    def stable(state):
        hits=0
        for _ in range(24):
            hits=hits+1 if panel(frame())==state else 0
            if hits>=3:return True
            pause(2)
        return False
    def wait_for(expected):
        for _ in range(24):
            time.sleep(.12)
            if panel(frame())==expected:
                time.sleep(.25)
                if panel(frame())==expected:return
        raise ValueError('未開啟'+kind+'，請確認標籤和距離')
    def click(key,state):
        im=frame()
        pt=find(im,key)
        if not pt or panel(im)!=state:raise ValueError('無法確認'+kind+'標籤，未點擊')
        time.sleep(.12)
        im=frame()
        if panel(im)!=state or find(im,key)!=pt:raise ValueError('標籤位置變動，未點擊')
        guard();a.click(*pt);a.moveTo(1020,750)
    time.sleep(.2)
    current=panel(frame())
    if kind=='助手' and current=='bank':return
    if kind=='助手' and current=='shop':kind='商店'
    if kind=='助手':kind='倉庫'
    target={'商店':'shop','倉庫':'bank','鑄匠台':'bench'}[kind]
    hud.post('開啟'+kind+'中')
    guard();a.moveTo(1020,750);time.sleep(.18)
    current=panel(frame())
    if current!=target and current in ('bank','shop','bench','talk') and not (target=='shop' and current=='talk'):
        guard();a.press('esc');wait_for('world');current='world'
    if current=='world':
        click({'shop':'angie','bank':'stash','bench':'forge'}[target],'world')
        current='talk' if target=='shop' else target
        if target!='shop':wait_for(current)
    if target=='shop' and current=='talk':
        hud.post('等待安潔對話')
        pause(10)
        if not stable('talk'):raise ValueError('未確認安潔對話，未點擊')
        for attempt in range(2):
            hud.post('開啟管理商店中' if not attempt else '重試管理商店')
            click('manage','talk')
            pause(12)
            if stable('shop'):break
            if attempt or not stable('talk'):
                raise ValueError('管理商店未開啟，已停止')

    if target!='shop' and panel(frame())!=target:raise ValueError('未確認'+kind+'畫面')
    if target=='shop':
        import geometry,catalog
        hud.post('確認商店分頁中')
        def ready():
            guard()
            shot=ImageGrab.grab()
            im=np.asarray(shot.convert('L'))
            if panel(im)!='shop':return None
            return bool(find(im,'tab') and find(im,'shop_list') and
                        geometry.grid(shot,'商店',catalog.defaults())=='商店')
        def confirmed(samples):
            hits=0
            for _ in range(samples):
                pause(2)
                ok=ready()
                hits=hits+1 if ok else 0
                if hits==2:return True
            return False
        if not confirmed(8):
            for attempt in range(2):
                hud.post('切換至商店分頁' if not attempt else '重試商店分頁')
                if not stable('shop'):raise ValueError('未確認商人視窗，未點擊商店')
                if confirmed(3):break
                if ready() is not False:
                    if confirmed(5):break
                    raise ValueError('商人視窗不穩，未點擊')
                guard();a.moveTo(245,110);pause(3)
                if panel(frame())!='shop':raise ValueError('商人視窗已關閉，未點擊')
                guard();a.click(245,110);a.moveTo(1020,750)
                pause(12)
                if confirmed(14):break
            else:raise ValueError('已點商店 2 次，仍未確認商店頁籤與格線')
    guard()
    hud.post('偵測'+kind+'中')
