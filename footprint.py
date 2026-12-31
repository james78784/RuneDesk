from pathlib import Path
import json,re

# Only apply built-in defaults when the user has not configured the class.
BUILTIN={
 (1,3):('法杖','單手法杖','wand','wands'),
 (1,4):('長杖','雙手法杖','staff','staves','warstaves','征戰長杖'),
 (2,3):('權杖','權杖類','sceptre','sceptres','scepters','德魯伊法器','druidic focus','druidic foci'),
 (1,2):('藥劑','flasks'),
}
for size,words in {
 (1,1):'戒指 項鍊 護身符 護符 珠寶 碑牌 換界石 符文 通貨 寶石 rings amulets jewels charms waystones tablets',
 (1,3):'匕首 daggers',
 (1,4):'長矛 細杖 長槍 spears quarterstaves',
 (2,2):'陷阱 輕盾 爪 魔符 traps bucklers claws talismans',
 (2,3):'法器 法器類 focus foci focuses 單手劍 單手斧 單手錘 單手鎚 鏈錘 鏈鎚 箭袋 圓盾 紋章盾 flails quivers targes',
 (2,4):'弓 十字弓 弩 雙手錘 雙手鎚 雙手斧 雙手劍 塔盾 bows crossbows',
}.items():BUILTIN[size]=BUILTIN.get(size,())+tuple(words.split())
for size,prefix in [((2,3),'one hand'),((2,4),'two hand')]:
    BUILTIN[size]+=tuple(prefix+' '+x for x in ('swords','maces','axes'))
class Table(dict):
    pass
bases={}
for tw,(size,en,group) in json.loads(Path(__file__).with_name('bases.json').read_text(encoding='utf8')).items():
    for n in (tw,en):
        bases[n.casefold()]=tuple(map(int,size))
ordered=sorted((n for n in bases if len(n)>=3),key=len,reverse=True)
def resolve(kind,head,sizes):
    if not sizes:return None,False
    if kind in getattr(sizes,'manual',()):return sizes[kind],False
    if kind in sizes:return sizes[kind],True
    for line in reversed(head[2:]):
        n=line.strip().casefold()
        if n in bases:return bases[n],True
        if len(head)==3:
            hit=next((k for k in ordered if n.endswith(k)),None)
            if hit:return bases[hit],True
    if any(line.strip().endswith('法器') for line in head[2:]):
        return sizes.get('法器',(2,3)),True
    return None,True
def load():
    groups=json.loads(Path(__file__).with_name('sizes.json').read_text(encoding='utf-8-sig'))
    out=Table()
    for key,types in groups.items():
        if not re.fullmatch('[1-4]x[1-4]',key):raise ValueError('尺寸必須為寬x高')
        for t in types:
            k=t.strip().casefold()
            if not k or k in out:raise ValueError('尺寸表有空白或重複物品種類')
            out[k]=tuple(map(int,key.split('x')))
    out.manual=set(out)
    for size,types in BUILTIN.items():
        for t in types:out.setdefault(t,size)
    return out

class Coverage:
    def __init__(self,jobs,sizes):
        self.occupied={(x,y) for x,y,pos in jobs}
        self.used=set()
        self.sizes=sizes
        self.unknown=set()
    def mark(self,x,y,raw):
        m=re.match(r'^(?:物品種類|Item Class)[:：][ \t]*([^\r\n]+)',raw)
        if not m:return
        kind=m[1].strip().casefold()
        head=raw.split('--------',1)[0].rstrip().splitlines()
        size,self.estimated=resolve(kind,head,self.sizes)
        if size is None and self.sizes and kind not in self.unknown:
            self.unknown.add(kind)
            try:
                path=Path(__file__).with_name('unknown_types.txt')
                if not path.exists() or kind not in path.read_text(encoding='utf8').splitlines():
                    with path.open('a',encoding='utf8') as log:print(kind,file=log)
            except OSError:pass
        w,h=size or (1,1)
        block={(x+i,y+j) for i in range(w) for j in range(h)}
        if block<=self.occupied and not block.intersection(self.used):
            self.used.update(block)
            return (w,h)
        else:self.used.add((x,y))
