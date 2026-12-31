"""One immutable input snapshot per batch. No re-enumeration after retrieval."""
from dataclasses import dataclass
import re
import footprint

@dataclass(frozen=True)
class Material:
    pos: tuple
    raw: str
    base: str
    kind: str
    size: tuple

def parse(raw,pos,sizes):
    raw=raw.strip()
    head=raw.split('--------',1)[0].strip().splitlines()
    if len(head)<3:return
    match=re.fullmatch(r'(?:物品種類|Item Class)[:：]\s*(.+)',head[0])
    if not match or not re.fullmatch(r'(?:稀有度|Rarity)[:：]\s*(?:稀有|Rare)',head[1]):return
    if re.search(r'污染|腐化|未鑑定|未鑒定|未辨識|已複製|鏡像|Corrupted|Unidentified|Mirrored',raw,re.I):return
    kind=match[1].strip()
    size,_=footprint.resolve(kind.casefold(),head,sizes)
    if not size or len(head)<4:return
    return Material(pos,raw,head[-1].strip(),kind,tuple(size))

def snapshot(cells,read):
    sizes=footprint.load()
    found=[];seen=set();skip=0
    for pos in sorted(cells):
        if pos in seen:continue
        raw=read(pos).strip()
        item=parse(raw,pos,sizes)
        if not item:
            skip+=1
            continue
        x,y=pos
        w,h=item.size
        block={(x+i,y+j) for i in range(w) for j in range(h)}
        if not block<=cells.keys() or seen&block:
            raise ValueError(f'{pos} 尺寸與占格不符，停止')
        for other in sorted(block-{pos}):
            if read(other).strip()!=raw:raise ValueError(f'{pos} 跨格資料不同，停止')
        seen.update(block)
        found.append(item)
    buckets={};groups=[]
    for item in found:
        key=(item.kind,item.base,item.size)
        group=buckets.setdefault(key,[])
        group.append(item)
        if len(group)==3:
            groups.append(tuple(group));buckets[key]=[]
    return sorted(groups,key=lambda group:group[0].pos),skip+len(found)-3*len(groups)

def execute(groups,io):
    positions=[m.pos for group in groups for m in group]
    if len(positions)!=len(set(positions)):raise ValueError('原料位置重複')
    for number,group in enumerate(groups,1):
        if len(group)!=3 or len({(m.kind,m.base,m.size) for m in group})!=1:raise ValueError('原料不相容')
        if number==1 and not getattr(io,"empty_verified",False):io.expect(0,False)
        io.check_positions(group)
        if hasattr(io,'transfer_three'):
            io.transfer_three([io.cells[item.pos] for item in group])
            io.expect(3,False)
        else:
            for i,item in enumerate(group):
                io.log(f'第 {number} 組，投入 {i+1}/3 ｜ {item.pos}')
                io.transfer(io.cells[item.pos])
                io.expect(i+1,False)
        io.log(f'第 {number} 組，獻祭')
        io.sacrifice()
        io.wait(io.seconds)
        io.expect(0,True)
        io.transfer(io.output)
        io.expect(0,False)
        io.log(f'已回收第 {number} 組 ｜ {group[0].base}')

def quick_groups(cells,skip_cells=0):
    if not 0<=skip_cells<60:raise ValueError('略過格數須為 0–59')
    positions=[(x,y) for x,y in sorted(cells) if (x-1)*5+y>skip_cells]
    rows=[Material(p,'','依位置','單格',(1,1)) for p in positions]
    return [tuple(rows[i:i+3]) for i in range(0,len(rows)-2,3)],len(rows)%3
