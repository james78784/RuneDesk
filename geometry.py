import numpy as np

def fit(a,x,y,n,m,step):
    def axis(z,base,count):
        p=np.percentile(z,35,axis=0)
        idx=np.arange(1,count)
        if count==24:idx=idx[::2]
        edges=np.rint(base+idx*step).astype(int)
        def score(offset):
            q=edges+offset
            return np.median(np.maximum(p[q],p[q+1])-(p[q-4]+p[q+5])/2)
        strength,off=max((score(j),j) for j in range(-4,5))
        return strength,base+off+.5
    sx,l=axis(a[y+4:int(y+step*m)-4],x,n)
    sy,t=axis(a.T[x+4:int(x+step*n)-4],y,m)
    return min(sx,sy),[round(l+step*.5),round(t+step*.5),round(l+step*(n-.5)),round(t+step*(m-.5))]
def measure(im,kind,d):
    a=np.asarray(im.convert('RGB'))[:,:,0].astype(float)
    if a.shape!=(1080,1920):raise ValueError('請在主螢幕使用 1920×1080')
    shop=kind=='商店'
    sy=127 if shop else 93
    found=[]
    for x in range(660,672):
        vals=a[:,x]
        ok=(vals>49)&(vals<89)
        for y in range(87,134):
            if not ok[y] or ok[y-1] or sum(ok[y:y+20])<17:continue
            bad=np.flatnonzero(np.convolve((~ok[y:]).astype(int),np.ones(7),'valid')>=6)
            if not len(bad):continue
            length=int(bad[0])+1
            n=round(length/23.65)
            if n>=1 and abs(length-n*23.65)<6:
                found.append((n,-abs(x-665),-abs(y-sy+2),x,y,length))
    if not found:raise ValueError('沒有找到分頁清單，請展開並釘選')
    n,_,_,x,y,length=max(found)
    if abs(y+2-sy)>6:raise ValueError('畫面與所選的商店／倉庫不符')
    dx=x-665;dy=y+2-sy
    crop=a[y+5:y+length-4]
    bars=[q for q in range(x+90,min(x+410,1050)) if np.mean((crop[:,q]>49)&(crop[:,q]<99))>.88 and np.median(crop[:,q]-crop[:,q-2])>15]
    if not bars:raise ValueError('找不到完整清單右框，請先移開游標')
    right=bars[0]
    d['box'][kind+'清單']=[x+43,y+2,right-2,y+2+23.64]
    d['box']['頁籤列' if shop else '倉庫頁籤列']=[16+dx,y+3,650+dx,y+34]
    d.setdefault('counts',{})[kind]=n
    return n,grid(im,kind,d)
def grid(im,kind,d):
    a=np.asarray(im.convert('RGB'))[:,:,0].astype(float)
    if a.shape!=(1080,1920):raise ValueError('僅支援主螢幕 1920×1080')
    shop=kind=='商店'
    x,y,_,_=d['box'][kind+'清單']
    left=x-691;top=y+33
    sb,bag=fit(a,1271,590,12,5,52.55)
    if sb>5:d['box']['背包']=bag;d['bag_ok']=True
    else:d['bag_ok']=False
    s,small=fit(a,left,top,12,12,52.55)
    b,large=fit(a,left,top,24,24,26.275)
    if not shop and b<=6 and dense_quad(im):
        d['box']['大倉']=[30,139,634,743]
        return '大倉'
    if not shop and b>6 and b>s*.5:
        d['box']['大倉']=large;return '大倉'
    if s>6:
        k='商店' if shop else '小倉';d['box'][k]=small;return k
    return '待確認'

def dense_quad(im):
    """A full 24x24 page can hide the lines. Require 26px repeats on both axes."""
    if im.size!=(1920,1080):return False
    a=np.asarray(im.crop((17,126,647,756)).convert('L'),dtype=np.float32)
    for z in (a,a.T):
        def similarity(k):
            u=z[k:];v=z[:-k]
            if min(u.std(),v.std())<12:return 0.
            return float(((u-u.mean())*(v-v.mean())).mean()/(u.std()*v.std()))
        peak=similarity(26)
        if peak<.5 or peak-max(similarity(13),similarity(39))<.3:return False
    return True
