import numpy as np
import catalog,geometry

def layout(im):
    a=np.asarray(im)[:,:,0]
    if a.shape!=(1080,1920):raise ValueError('請使用 1920×1080')
    d=catalog.defaults()
    def fit(x,y,n,m,step):
        return geometry.fit(a[y-0:int(y+step*m)+6,x:int(x+step*n)+6].astype(float),0,0,n,m,step)
    def grid(k,x,y,n,m,step):
        strength,box=fit(x,y,n,m,step)
        return strength,(k,[b+offset for b,offset in zip(box,[x,y,x,y])],n,m)
    sb,bag=grid('背包',1271,590,12,5,52.55)
    if sb<=5:raise ValueError('無法確認背包格線')
    d['box']['背包']=bag[1]
    occupied={(x-1,y-1) for x,y,_ in catalog.occupied(im,d,'背包')}
    # The merchant has a second header and a gold plus button.
    merchant=a[95:120,295:450].mean()>90 and a[126:150,600:624].mean()>67
    if merchant:
        # Bright item art and coloured tab labels can mimic the shop header.
        # Check the staggered 24x24 lattice before accepting that header.
        faces=border_grid(im,24,95)[0]
        complete=faces.sum(2)>=3
        if (complete.sum()>=6 and complete.any(0).sum()>=2 and complete.any(1).sum()>=2
                and complete.sum()>(shop_grid(im,95)[0].sum(2)>=3).sum()):
            return ('大倉',d['box']['大倉'],24,24),occupied
        plus=a[133:151,603:621]
        merchant=(plus>177).sum(0).max()>=12 and (plus>177).sum(1).max()>=12
    if merchant:
        strength,g=grid('商店',17,161,12,12,52.55)
        if strength<=6:g=('商店',d['box']['商店'],12,12)
        return g,occupied
    rgb=np.asarray(im)
    def rim(y):
        r,g,b=rgb[y-3:y+4,48:620].transpose(2,0,1)
        return ((g>45)&(g>=r)&(b<42)).mean(axis=1).max()>.8
    for name,top,bottom,box in [('地圖',335,738,[67,367,600,706]),('碎片／碑牌',316,720,[68,346,601,685])]:
        if rim(top) and rim(bottom):return (name,box,12,8),occupied
    strength,g=grid('大倉',17,126,24,24,26.275)
    # A small slot has a bright icon at its centre. Require actual
    # mid-cell border segments before splitting a 12x12 layout.
    if strength>6:
        large=border_grid(im,24,95)[0]
        small=border_grid(im,12,95)[0]
        large_hits=int((large.sum(2)>=3).sum())
        small_hits=int((small.sum(2)>=3).sum())
        if small_hits and small_hits>large_hits:
            return ('小倉',d['box']['小倉'],12,12),occupied

    if strength>6:return g,occupied
    if geometry.dense_quad(im):return ('大倉',d['box']['大倉'],24,24),occupied
    strength,g=grid('小倉',17,126,12,12,52.55)
    if strength>6:return g,occupied
    hits=[]
    for k,x,y in [('地圖',43,343),('碎片／碑牌',44,322)]:
        strength,g=grid(k,x,y,12,8,48.5)
        if strength>6:hits.append(g)
    if len(hits)!=1:raise ValueError('格線不明，請確認分頁或移開提示框')
    return hits[0],occupied

def slots(im,grid,threshold):
    k,(x,y,X,Y),n,m=grid
    if k=='商店':
        faces,cx,cy=shop_grid(im,threshold)
        return {(i,j):((int(cx[i]),int(cy[j])),faces[i,j].tolist())
                for i in range(12) for j in range(12)}
    if k in ('大倉','小倉'):
        faces,dx,dy=border_grid(im,n,threshold)
        # Thick outlines can span multiple pixels. Only fall back when
        # no thin complete frames exist, or the slot interior is solid.
        if (faces.sum(axis=2)==4).any():
            out={}
            pixels=np.asarray(im)
            for i in range(n):
                for j in range(m):
                    u,v=round(x+i*(X-x)/(n-1)),round(y+j*(Y-y)/(m-1))
                    sides=faces[i,j].tolist()
                    if sum(sides)==2 and pixels[v-8:v+9,u-8:u+9].min()>=threshold:
                        sides=[True]*4
                    out[i,j]=((u,v),sides)
            return out
    rad=int(min((X-x)/(n-1),(Y-y)/(m-1))*.5)
    a=np.asarray(im)[:810,:660].mean(axis=2)
    u,v=np.meshgrid(np.rint(np.linspace(x,X,n)).astype(int),np.rint(np.linspace(y,Y,m)).astype(int),indexing='ij')
    u=u[:,:,None,None];v=v[:,:,None,None]
    t=np.arange(-rad//2,rad//2)
    d=np.arange(rad-3,rad+(3 if m==8 else 1))[:,None]
    sides=np.stack([np.median(a[v+b*d+h*t,u+h*d+b*t].max(axis=2),axis=2)>=threshold
                    for h,b in [(1,0),(-1,0),(0,1),(0,-1)]],axis=2)
    return {(i,j):((int(u[i,j,0,0]),int(v[i,j,0,0])),sides[i,j].tolist()) for i in range(n) for j in range(m)}

def place(used,w,h):
    for x in range(13-w):
        for y in range(6-h):
            cells={(x+i,y+j) for i in range(w) for j in range(h)}
            if not cells&used:
                used.update(cells)
                return True
    return False

def plan(im,threshold,read,guard,*,craft_at=None):
    grid,used=layout(im)
    k,box,n,m=grid
    if craft_at is not None:
        x,y,X,Y=box
        r=(X-x)/(n-1)/2
        if not (x-r<=craft_at[0]<=X+r and y-r<=craft_at[1]<=Y+r):
            raise ValueError('第二次請指向倉庫物品區')
    special=k in ('地圖','碎片／碑牌')
    points=slots(im,grid,threshold)
    dense=k in ('大倉','小倉') and sum(sum(s)>=3 for _,s in points.values())>=n*m*.9
    pixels=np.asarray(im)
    taken=set();extra=[];items=[];start=len(used)
    for (x,y),(pos,s) in points.items():

        if (x,y) in taken or (sum(s)<3 and not (s[1] and s[3])):continue
        guard()
        w=h=1
        if k=='商店':
            size=shop_size(points,x,y)
            if not size:continue
            w,h=size
        elif sum(s)<3 or (not special and not dense and s[1] and s[3] and not (s[0] and s[2])):
            if special:continue
            while w<min(4,n-x) and not points[x+w-1,y][1][0] and points[x+w,y][1][3]:w+=1
            while h<min(4,m-y) and not points[x,y+h-1][1][2] and points[x,y+h][1][1]:h+=1
        block={(x+i,y+j) for i in range(w) for j in range(h)}
        if taken&block:continue
        edges=[[(x+w-1,y+j) for j in range(h)],[(x,y+j) for j in range(h)],
               [(x+i,y+h-1) for i in range(w)],[(x+i,y) for i in range(w)]]
        if sum(all(points[c][1][side] for c in edge) for side,edge in enumerate(edges))<3:continue
        u,v=pos
        r=8 if n==24 else 16
        if special and np.percentile(pixels[v-r:v+r,u-r:u+r].max(axis=2),90)<95:continue
        taken.update(block)
        if craft_at is not None or (len(used)<60 and place(used,w,h)):
            signature=()
            if k=='商店':
                tile=pixels[v-r:v+r,u-r:u+r]
                signature=tuple(tile.reshape(4,8,4,8,3).mean(axis=(1,3)).astype(int).ravel())
            items.append((pos,w,h,signature))
        else:extra.append(pos)
    return k,items,start,len(used),extra

def bag_changed(before,after):
    delta=np.abs(np.asarray(before,dtype=np.int16)-np.asarray(after,dtype=np.int16)).max(axis=2)
    return np.count_nonzero(delta>35)>=45

def same_plan(a,b):
    if a[0]!=b[0] or a[2:]!=b[2:] or len(a[1])!=len(b[1]):return False
    for x,y in zip(a[1],b[1]):
        if x[:3]!=y[:3]:return False
        if x[3] and np.max(np.abs(np.asarray(x[3])-np.asarray(y[3])))>20:return False
    return True

def bag_count(im):
    return len(catalog.occupied(im,catalog.defaults(),'背包'))

def retry_points(original,frame,threshold,remaining):
    k,items,start,end,_=original
    count=bag_count(frame)
    if count<=start or count>=end or any((w,h)!=(1,1) for _,w,h,_ in items):
        return []
    try:
        grid,_=layout(frame)
    except ValueError:
        return []
    if grid[0]!=k:return []
    current=slots(frame,grid,threshold)
    pixels=np.asarray(frame)
    out=[]
    for pos in remaining:
        x,y=pos
        match=next((s for (u,v),s in current.values() if abs(x-u)<=2 and abs(y-v)<=2),None)
        if not match or sum(match)<3:continue
        r=8 if k=='大倉' else 16
        tile=pixels[y-r:y+r,x-r:x+r]
        if np.percentile(tile.max(axis=2),90)<(95 if grid[3]==8 else 35):continue
        out.append(pos)
        if len(out)>=end-count:break
    return out

def border_grid(im,n,threshold):
    # Interior pixels of each border in the 1080p UI. Each side belongs
    # to one slot even when two lit rectangles share a boundary.
    xs=[18,44,70,96,123,149,175,201,228,254,280,306,333,359,385,411,438,464,490,516,543,569,595,621,648]
    ys=[128,154,180,207,233,259,285,312,338,364,390,417,443,469,495,522,548,574,600,627,653,679,705,732,758]
    # Derive small slots independently, since the large grid rounds differently.
    if n==12:
        xs=[16,68,121,173,226,278,331,383,436,488,541,593,646]
        ys=[128,180,233,285,338,390,443,495,548,600,653,705,758]
    a=np.asarray(im)[:805,:660].mean(axis=2)
    def axis(p,edges,cross):
        e=np.array(edges)
        loc=np.stack([e[:-1],e[1:]-1])
        t=np.array(cross[:-1])[:,None]+np.arange(5,21 if n==24 else 46)
        samples=p[loc[None,:,:,None,None]+np.arange(-3,4)[:,None,None,None,None],t]
        score=(samples>=threshold).mean(axis=-1)
        ranks=(score**5).sum(axis=(1,2,3)) + 3*(score.min(axis=1)**5).sum(axis=(1,2)) - .01*np.abs(np.arange(-3,4))
        shift=int(ranks.argmax())
        return score[shift]>.63,shift-3
    (left,right),dx=axis(a.T,xs,ys)
    (top,bottom),dy=axis(a,ys,xs)
    faces=np.stack([right,left,bottom.T,top.T],axis=2)
    return faces,dx,dy

def shop_size(points,x,y):
    def edge(i,j,side):return points[i,j][1][side]
    if not edge(x,y,1) or not edge(x,y,3):return
    for w in range(1,min(4,12-x)+1):
        if not edge(x+w-1,y,3):break
        if not edge(x+w-1,y,0):continue
        for h in range(1,min(4,12-y)+1):
            if not edge(x,y+h-1,1):break
            if not edge(x,y+h-1,2):continue
            if all(edge(x+i,y+h-1,2) for i in range(w)) and all(edge(x+w-1,y+j,0) for j in range(h)):
                return w,h
            break
        break

def shop_grid(im,threshold):
    # Each highlighted cell owns a one-pixel line INSIDE its boundary.
    # A shared boundary may have two, one or zero illuminated sides.
    a=np.asarray(im)[:812,:670].mean(axis=2)
    def axis(p,start,cross,offset=0):
        nominal=(np.floor if start==18 else np.ceil)(start+np.arange(13)*52.5).astype(int)
        t=np.rint(cross+offset+np.arange(12)*52.5).astype(int)[:,None]+np.arange(10,42)
        offsets=np.arange(-8,9)
        loc=nominal[:,None]+offsets
        samples=p[loc[:,:,None,None],t]
        # Score straight, continuous strokes, not the brightest item pixel.
        coverage=(samples>=threshold).mean(axis=-1)
        strokes=np.where(coverage>=.78,coverage**5,0.)
        evidence=strokes.sum(axis=2)
        pairs=evidence[:,1:]+evidence[:,:-1]
        pairs[0]=evidence[0,1:]
        pairs[-1]=evidence[-1,:-1]
        # Fit a shared translation, then refine every separator locally.
        shifts=offsets[1:]
        base=shifts[np.argmax(pairs.sum(axis=0)-.04*abs(shifts))]
        dist=abs(shifts-base)
        ranks=pairs-.08*dist
        ranks[:,dist>2]=-1
        best=ranks.argmax(axis=1)
        edges=nominal+shifts[best]
        idx=np.arange(13)
        first=coverage[idx,best+1][:-1]>.70
        last=coverage[idx,best][1:]>.70
        return first,last,(edges[1:]+edges[:-1])//2,base
    left,right,x,dx=axis(a.T,18,163)
    top,bottom,y,dy=axis(a,163,18,dx)
    if dy:left,right,x,_=axis(a.T,18,163,dy)
    return np.stack([right,left,bottom.T,top.T],axis=2),x,y
