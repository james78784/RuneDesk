import numpy as np

def patches(im,pts):
    return np.array([np.asarray(im.crop((x-19,y-19,x+19,y+19)).resize((16,16))) for x,y in pts])

def title(im):
    return np.asarray(im.crop((535,164,718,196)).convert('L').resize((40,10)))

def diff(a,b):
    return (np.abs(a.astype(float)-b).max(axis=3)>27).mean(axis=(1,2))

def matches(im,d,count,output):
    if im.size!=(1920,1080):return False
    if np.abs(title(im).astype(float)-d['title']).mean()>18:return False
    current=patches(im,d['points'])
    delta=diff(current,np.asarray(d['ref']))
    gold=float(current[4,:,:,0].mean()-current[4,:,:,2].mean())>13
    return (sum(delta[:3]>.13)==count and sum(delta[:3]<.06)==3-count
            and (delta[3]>.13 if output else delta[3]<.06)
            and (gold if count==3 else not gold and delta[4]<.15))
