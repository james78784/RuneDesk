def inherit(old,rows):
    by_name={p['name']:p for p in old}
    for p in rows:
        prev=by_name.get(p['name'])
        if prev is None:continue
        if prev.get('protected') is True:
            p['protected']=True
        elif prev.get('protected') is False and prev['idx']==p['idx'] and '#' not in p['name']:
            p['protected']=False

def jobs(pages,data,protected,ids=None):
    result=[]
    for page in pages:
        if page.get('protected') is not protected:continue
        items=[(i,pos,raw) for i,(pos,raw,q,r) in data.items()
               if r==page and q[0]>q[1] and (ids is None or i in ids)]
        if items:result.append((page,items))
    return result

def check(original,current):
    if original!=current:
        raise RuntimeError('商店分頁設定已變更，請關閉並重開降價視窗')
