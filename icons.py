import numpy as np,json,pathlib
types=['通貨','輿圖','小倉','大倉','精髓','可鑲嵌物品','碎片','譫妄','裂痕','祭祀','深淵','探險','藥劑','聖物','寶石','其他','待確認']
def feature(im,x,y):
    a=np.asarray(im.crop((x-20,y-9,x-3,y+9)).convert('RGB'),float)
    a-=np.median(a,axis=(0,1))
    a=np.diff(a,axis=0)
    return a/(np.linalg.norm(a)+1e-9)
def classify(im,x,y):
    f=feature(im,x,y)
    scores={}
    for name,vec in refs:
        v=np.asarray(vec)/10000
        scores[name]=max(scores.get(name,0),max(float((f*np.roll(v,j,axis=0)).sum()) for j in (-2,-1,0,1,2)))
    top=sorted(scores,key=scores.get,reverse=True)
    return top[0] if scores[top[0]]>.48 and scores[top[0]]-scores[top[1]]>.07 else '待確認'
file=pathlib.Path(__file__).with_name('icons.json')
refs=json.loads(file.read_text()) if file.exists() else []
