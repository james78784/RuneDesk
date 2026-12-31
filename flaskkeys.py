import ctypes as c,time
names={**{k:chr(k) for k in [*range(48,58),*range(65,91)]},**{96+i:'Num '+str(i) for i in range(10)},**{112+i:'F'+str(i+1) for i in range(12)},32:'Space',37:'←',38:'↑',39:'→',40:'↓',4:'滑鼠中鍵',5:'滑鼠側鍵 1',6:'滑鼠側鍵 2',**dict(zip(range(186,193),[';', '=', ',', '-', '.', '/', '~'])),219:'[',220:'反斜線',221:']',222:'單引號'}
reserved={114,115,117,119,120,121,123}
pads={1:'↑',2:'↓',4:'←',8:'→',16:'Start',32:'Back',64:'LS',128:'RS',256:'LB',512:'RB',4096:'A',8192:'B',16384:'X',32768:'Y',65536:'LT',131072:'RT'}
def label(v):return '手把 '+pads[-v] if v<0 else names[v]
def valid(v,other):return (v in names or -v in pads) and v!=other
def decode(mask,l,r):
    out={-k for k in pads if mask&k}
    if l>=100:out.add(-65536)
    if r>=100:out.add(-131072)
    return out
class Output:
    def __init__(self):
        self.pad=None;self.x=None
        for lib in ('xinput1_4','xinput1_3','xinput9_1_0'):
            try:self.x=c.WinDLL(lib).XInputGetState;break
            except (OSError,AttributeError):pass
    def held(self,down):
        out={v for v in names if down(v)}
        if self.x:
            buf=(c.c_ubyte*16)()
            for i in range(4):
                if self.x(i,c.byref(buf))==0:out.update(decode(buf[4]+256*buf[5],buf[6],buf[7]))
        return out
    def initpad(self):
        if self.pad is None:
            try:
                import vgamepad
                self.button=vgamepad.XUSB_BUTTON;self.pad=vgamepad.VX360Gamepad()
            except Exception as e:raise RuntimeError('手把輸出未就緒，請查看手把說明') from e
    def send(self,v):
        from controls import ms
        if v<0:
            self.initpad()
            try:
                if v==-65536:self.pad.left_trigger(value=255)
                elif v==-131072:self.pad.right_trigger(value=255)
                else:self.pad.press_button(button=self.button(-v))
                self.pad.update();time.sleep(ms('pad'))
            finally:self.pad.reset();self.pad.update()
            return
        u=c.windll.user32
        if u.GetAsyncKeyState(v)&32768:return
        def emit(up):
            if v in (4,5,6):u.mouse_event((64 if up else 32) if v==4 else (256 if up else 128),0,0,max(0,v-4),0)
            else:u.keybd_event(v,u.MapVirtualKeyW(v,0),(1 if 37<=v<=40 else 0)|(2 if up else 0),0)
        emit(False)
        try:time.sleep(ms('press'))
        finally:emit(True)
