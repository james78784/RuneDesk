from controls import cfg,triggers,ms
import time,ctypes as c
class Repeat:
    def __init__(self):
        self.pending=set();self.enabled=False;self.physical=set();self.blocked=set();self.target=None;self.until=0;self.next=0;self.listener=None;self.hwnd=0
    def toggle(self):
        if self.enabled:self.stop();return
        from pynput.mouse import Listener
        if self.listener is None:
            self.listener=Listener(win32_event_filter=self.event);self.listener.start();self.listener.wait()
        self.enabled=True
    def event(self,msg,data):
        if data.flags&1:return
        if msg not in (513,514,516,517,519,520,523,524):return
        v={513:1,514:1,516:2,517:2,519:4,520:4}.get(msg,4+(data.mouseData>>16))
        if msg in (513,516,519,523):
            if self.enabled and self.hwnd and c.windll.user32.GetForegroundWindow()==self.hwnd and any(cfg[k]==v for k in triggers):
                self.blocked.add(v);self.physical.add(v);self.pending.add(v);self.listener.suppress_event()
        elif v in self.blocked:
            self.physical.discard(v);self.blocked.discard(v);self.next=0;self.listener.suppress_event()
    def release(self):
        if self.target:
            v=self.target;self.target=None
            c.windll.user32.mouse_event({1:4,2:16,4:64,5:256,6:256}[v],0,0,max(0,v-4),0)
    def stop(self):
        self.pending.clear();self.enabled=False;self.physical.clear();self.release();self.next=0;self.hwnd=0
    def tick(self,hwnd,down):
        self.hwnd=hwnd
        if not self.enabled:return
        if not hwnd:self.stop();return
        now=time.monotonic()
        k=next((k for k in triggers if (cfg[k] in (self.physical|self.pending) if cfg[k]<=6 else down(cfg[k]))),None)
        if self.target and (now>=self.until or not k):self.release()
        if not k:self.next=0;return
        if not self.target and now>=self.next:
            self.pending.discard(cfg[k]);v=cfg[k+'out'];self.target=v;self.until=now+ms('hold');self.next=now+ms(k+'ms')
            c.windll.user32.mouse_event({1:2,2:8,4:32,5:128,6:128}[v],0,0,max(0,v-4),0)
