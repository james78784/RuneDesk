import re

REGEX='Regex 高亮物品'
LAST='上一步成功處理的物品'
COUNT='指定詞綴數量'
MODES=(REGEX,LAST)

def validate(steps):
    for i,s in enumerate(steps):
        mode=s.get('mode',REGEX)
        err=f'步驟 {i+1} '
        if mode not in MODES:raise ValueError(err+'請重新選擇目標方式')
        if mode==REGEX and not s.get('regex','').strip():raise ValueError(err+'請填寫 Regex')
        if mode==LAST:
            if not i:raise ValueError('第一步無法選用上一步')
            if any(s[k]!=steps[i-1][k] for k in ('shape','kind')):
                raise ValueError(err+'須與上一步的種類和尺寸一致')

def query(s):
    mode=s.get('mode',REGEX)
    if mode not in MODES:raise ValueError('請重新選擇目標方式')
    return '' if mode==LAST else s['regex'].strip()

def affixes(raw,kind):
    lines=raw.strip().splitlines()
    if len(lines)<3 or not re.fullmatch(r'物品種類[:：]\s*'+re.escape(kind),lines[0]):return
    if not re.fullmatch(r'稀有度[:：]\s*(魔法|稀有)',lines[1]):return
    if re.search(r'未鑑定|未揭露|已[污汙]染|被褻瀆的詞綴|已鏡像',raw):return
    count=0
    for line in lines:
        if not line.lstrip().startswith('{'):continue
        if re.fullmatch(r'\s*\{\s*(前綴|後綴)(?:\s+[^{}]*)?\}\s*',line):count+=1
        elif not re.match(r'\s*\{\s*(固定詞綴|附魔詞綴|符文詞綴)',line):return
    if not count or count>6 or ('魔法' in lines[1] and count>2):return
    return count

def filter_count(s,points,read):
    result={}
    for p in points:
        raw=read(p)
        if affixes(raw,s['kind'])==int(s['affixes']):result[p]=raw
    return result

def check_previous(raw,s):
    if not re.search(r'(?m)^物品種類[:：][ \t]*'+re.escape(s['kind'])+r'\s*$',raw):
        raise RuntimeError('上一步物品種類不符')
    if s['kind']=='碑牌' and s['currency'].endswith('崇高石'):
        if affixes(raw,s['kind'])!=3 or not re.search(r'(?m)^稀有度[:：][ \t]*稀有\s*$',raw):
            raise RuntimeError('上一步碑牌未確認為稀有三詞，停止補詞')


def icon(frame,p):
    import numpy as np
    x,y=p
    return np.asarray(frame.crop((x-10,y-10,x+10,y+10)).convert('L'),dtype=float)

def same_icon(frame,p,reference):
    import numpy as np
    a=icon(frame,p)
    a=a-a.mean()
    b=reference-reference.mean()
    denom=np.linalg.norm(a)*np.linalg.norm(b)
    return denom>0 and np.sum(a*b)/denom>.78
