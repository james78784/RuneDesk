"""Reuse a small top-down BGRA surface for one deposit batch."""
import ctypes as c
import struct
from contextlib import contextmanager
import numpy as np

@contextmanager
def tile_reader():
    g=c.WinDLL('gdi32',use_last_error=True)
    u=c.WinDLL('user32',use_last_error=True)
    P,I=c.c_void_p,c.c_int
    def bind(fn,result,*args):
        fn.argtypes=args
        fn.restype=result
        return fn
    get=bind(u.GetDC,P,P)
    release=bind(u.ReleaseDC,I,P,P)
    create=bind(g.CreateCompatibleDC,P,P)
    dib=bind(g.CreateDIBSection,P,P,P,I,c.POINTER(P),P,I)
    select=bind(g.SelectObject,P,P,P)
    copy=bind(g.BitBlt,I,P,I,I,I,I,P,I,I,I)
    flush=bind(g.GdiFlush,I)
    delete=bind(g.DeleteObject,I,P)
    close=bind(g.DeleteDC,I,P)
    info=c.create_string_buffer(struct.pack('<IiiHHIIiiII',40,38,-38,1,32,0,0,0,0,0,0))
    bits=P()
    src=get(None)
    dst=bmp=old=None
    try:
        if not src:raise c.WinError(c.get_last_error())
        dst=create(src)
        bmp=dib(src,info,0,c.byref(bits),None,0)
        if not dst or not bmp or not bits.value:raise c.WinError(c.get_last_error())
        old=select(dst,bmp)
        if not old:raise c.WinError(c.get_last_error())
        pixels=np.ctypeslib.as_array((c.c_ubyte*(38*38*4)).from_address(bits.value)).reshape(38,38,4)
        def read(p):
            x,y=p
            if not copy(dst,0,0,38,38,src,x-19,y-19,0xCC0020) or not flush():
                raise RuntimeError('背包局部截圖失敗')
            return pixels[:,:,:3]
        yield read
    finally:
        if old:select(dst,old)
        if dst:close(dst)
        if bmp:delete(bmp)
        if src:release(0,src)
