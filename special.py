from destinations import AFF,order
import catalog,reforge,footprint,targeting as tg
FORGE='鑄匠台'
MOVE='移動物品'
def active(s):return s.get('special') in (FORGE,MOVE)
def validate(steps,sources,pages):
    for i,s in enumerate(steps):
        if s.get('special') not in (None,'','無',FORGE,MOVE):raise ValueError('未知特殊工藝')
        if not active(s):continue
        seq=order(s.get('dest'))
        if not seq or len(set(seq))!=len(seq):raise ValueError('請選擇不重複的存入目標')
        for dst in seq:
            if dst==AFF:continue
            if sum(p['name']==dst and p.get('type') in ('小倉','大倉') and bool(p.get('active')) for p in pages)!=1:
                raise ValueError('請重選已校準的小倉或大倉 ｜ '+dst)
            if dst in sources and not (s['special']==FORGE and sources==[dst]):raise ValueError('存入頁不可同時勾為來源頁，避免重複取出')
        if i+1<len(steps) and steps[i+1]['mode']==tg.LAST:raise ValueError('物品已移出原頁，下一步請重新搜尋')
def fit(blocked,w,h,n=12,m=5):
    used=set(blocked);spots=[]
    for x in range(1,n-w+2):
        for y in range(1,m-h+2):
            area={(x+i,y+j) for i in range(w) for j in range(h)}
            if not area&used:
                spots.append((x,y));used.update(area)
    return len(spots)
def cells(io,k='背包'):
    frame=io.frame()
    if k=='背包':
        import geometry
        d=catalog.defaults();geometry.grid(frame,'倉庫',d)
        if not d.get('bag_ok'):raise RuntimeError('背包格線無法確認')
    else:d=io.d['shared']
    return {(x,y):pos for x,y,pos in catalog.occupied(frame,d,k)}
def bucket(io,s,pts,shape):
    if s['special']==MOVE:return list(pts)
    groups={};out=[];sizes=footprint.load()
    for p in pts:
        text=io.read(p)
        if not text.startswith(('物品種類:', '物品種類：','Item Class:')):
            text=io.read(p)
            if not text.startswith(('物品種類:', '物品種類：','Item Class:')):raise RuntimeError('無法核對重鑄原料，未獻祭')
        item=reforge.parse(text,p,sizes)
        if not item or item.size!=shape:continue
        group=groups.setdefault((item.kind,item.base),[])
        group.append(p)
        if len(group)==3:out.extend(group);group.clear()
    io.log(f'可重鑄 {len(out)//3} 組，略過 {len(pts)-len(out)} 件')
    return out
def anchors(positions,w,h):
    left=set(positions);out=[]
    while left:
        x,y=min(left)
        area={(x+i,y+j) for i in range(w) for j in range(h)}
        if not area<=left:raise RuntimeError('物品占格與設定不符，請檢查背包')
        left-=area;out.append((x,y))
    return out
def deposit_affinity(io,src,bag,before,positions,w,h):
    index=0
    while index<len(positions):
        io.verify(src)
        index+=io.affinity_batch([bag[p] for p in positions[index:]])
        if index==len(positions):
            if set(cells(io))==set(before):return
            raise RuntimeError('相容性存入後背包不符，請核對剩餘物品')
        x,y=positions[index]
        expected=set(before)|{(u+i,v+j) for u,v in positions[index:] for i in range(w) for j in range(h)}
        removed={(x+i,y+j) for i in range(w) for j in range(h)}
        now=cells(io)
        if set(now)==expected:
            io.wait(.45)
            now=cells(io)
        if set(now)==expected-removed:
            index+=1
            continue
        if set(now)!=expected:
            raise RuntimeError('背包占格異常，停止以保留原有物品')
        io.log('相容性存入失敗，退回 '+src)
        io.switch(src);io.search('');io.verify(src)
        remaining=cells(io)
        if set(remaining)==expected-removed:
            index+=1
            continue
        if set(remaining)!=expected:raise RuntimeError('退回前背包已變動，停止')
        pending=positions[index:]
        io.verify(src)
        io.transfer_items([remaining[p] for p in pending],True)
        if set(cells(io))!=set(before):
            raise RuntimeError('相容性存入失敗，退回未完成，請檢查背包與來源頁 '+src)
        raise RuntimeError(f'相容性存入失敗，剩餘 {len(pending)} 件已退回 {src}，流程停止')

def execute(io,s,pts,dry,cancel):
    src=s['tab'];seq=order(s['dest']);route=' → '.join(seq);forge=s['special']==FORGE
    w,h=shape=tuple(map(int,s['shape'].split('x')))
    unit=3 if forge else 1
    pts=list(dict.fromkeys(pts))
    if s.get('mode')==tg.LAST:
        im=io.frame()
        if not all(tg.same_icon(im,p,s['_previous'][p]) for p in pts):raise RuntimeError('上一步物品已變動')
    queue=bucket(io,s,pts,shape)
    if s['cap']:queue=queue[:s['cap']//unit*unit]
    io.log(f"{s['special']} ｜ {src} → {route}，預計 {len(queue)} 件")
    if dry:return
    while queue:
        io.verify(src)
        before=cells(io)
        count=min(len(queue),fit(before,w,h))
        count=count//unit*unit
        if count==0:raise RuntimeError('背包沒有足夠連續空間')
        changed=False
        while seq:
            dst=seq[0]
            if dst==AFF:break
            changed=True
            io.switch(dst);io.search('');io.verify(dst)
            k=io.d['lookup'][dst]['type']
            free=fit(cells(io,k),w,h,*catalog.sizes[k]) if src!=dst else count
            if free:
                count=min(count,free*unit)
                break
            io.log(dst+' 已滿，略過');seq.pop(0)
        if not seq:raise RuntimeError('所選目標倉庫已滿或無連續空間，未再取出')
        if changed:
            io.switch(src);io.search(tg.query(s));io.verify(src)
        batch=queue[:count]
        if s.get('mode')==tg.LAST:
            im=io.frame()
            ok=all(tg.same_icon(im,p,s['_previous'][p]) for p in batch)
        else:ok=set(batch)<=set(io.highlighted(s)[0])
        if not ok:raise RuntimeError('原始目標位置已改變，停止取出')
        if set(cells(io))!=set(before):raise RuntimeError('背包內容已變動')
        io.log(f'{src} 取出 {count} 件 ｜ {w*h*count} 格')
        io.transfer_items(batch,False)
        after=cells(io)
        new=after.keys()-before.keys()
        if not before.keys()<=after.keys() or len(new)!=count*w*h:raise RuntimeError('取出格數不符，請核對背包，未獻祭')
        if forge:
            import navigate,bench_io
            navigate.enter('鑄匠台',cancel)
            bench=bench_io.IO(cancel,io.log);bench.quick=False
            bench.expect(0,False);bench.initial=bench.last_frame;bench.empty_verified=True
            bag=cells(io)
            if bag.keys()!=after.keys():raise RuntimeError('重鑄前背包變動')
            bench.cells={p:bag[p] for p in new}
            groups,skip=reforge.snapshot(bench.cells,bench.read)
            if skip or len(groups)*3!=count:raise RuntimeError('原料無法完整分組，未獻祭')
            reforge.execute(groups,bench)
            navigate.enter('倉庫',cancel)
        if dst!=AFF:io.switch(dst)
        elif forge:io.switch(src)
        io.search('');io.verify(src if dst==AFF else dst)
        bag=cells(io)
        positions=anchors(bag.keys()-before.keys(),w,h)
        if not before.keys()<=bag.keys() or len(positions)!=count//unit:raise RuntimeError('待存物品數量不符，請核對背包')
        if dst==AFF:
            io.log(f'相容性倉庫頁 ｜ Ctrl 逐件存入 {len(positions)} 件')
            deposit_affinity(io,src,bag,before,positions,w,h)
        else:
            io.log(f'{dst} ｜ Ctrl＋Shift 存入 {len(positions)} 件')
            io.verify(dst)
            io.transfer_items([bag[p] for p in positions],True)
            if cells(io).keys()!=before.keys():raise RuntimeError(dst+' 存入未完成，剩餘物品留在背包')
        queue=queue[count:]
        if queue:
            if dst!=AFF:io.switch(src)
            io.search(tg.query(s))
    io.log(s['special']+' 完成 ｜ '+route)
