import numpy as np
from pathlib import Path
BOX=(0,860,1920,1080)
def levels(img,cal):
    import cv2
    a=np.asarray(img)
    if a.shape!=(220,1920,3):raise ValueError('藥劑畫面尺寸不符')
    out=[]
    for j,(x,y) in enumerate(cal):
        rim=cv2.cvtColor(a[y-112:y-85,x-53:x+53],cv2.COLOR_RGB2GRAY)
        if cv2.matchTemplate(rim,refs[j],cv2.TM_CCOEFF_NORMED).max()<.58:
            out.append(None);continue
        band=a[y-78:y+79,x-20:x+21:2].astype(np.int16)
        c=band[:,:,j*2];other=band[:,:,2-j*2]
        good=(c>30)&(c-other>17)&(c-band[:,:,1]>8)
        lines=(good.sum(axis=1)>=10).astype(float)
        filled=np.flatnonzero(np.convolve(lines,np.ones(5),'valid')>=3)
        if not len(filled):out.append(0);continue
        start=filled[0]+2
        if lines[start:].mean()<.65:out.append(None);continue
        out.append(100 if start<7 else round((157-start)*100/157))
    return out
def calibrate(img):
    import cv2
    a=np.asarray(img)
    if a.shape!=(220,1920,3):raise ValueError('請使用主螢幕 1920×1080')
    points=[]
    for j,x in enumerate([133,1785]):
        region=cv2.cvtColor(a[:44,x-65:x+65],cv2.COLOR_RGB2GRAY)
        _,best,_,(dx,dy)=cv2.minMaxLoc(cv2.matchTemplate(region,refs[j],cv2.TM_CCOEFF_NORMED))
        if best<.72:raise ValueError('無法確認球體外框')
        points.append([x+dx-12,dy+112])
    if levels(img,points)!=[100,100]:raise ValueError('請先補滿生命與魔力，並確認球體未被遮擋')
    return points
def interval(opt):
    return max(opt['gap']/1000,opt['duration'] if opt['lock'] else 0)
def check(opt,value,streak,elapsed,need):
    low=streak+1 if opt['enabled'] and value is not None and value<opt['threshold'] else 0
    return low,low>=need and elapsed>=interval(opt)
def reference():
    with np.load(Path(__file__).with_name('orb_rims.npz')) as z:return z['rims']
refs=reference()
