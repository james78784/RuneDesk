import re
from targeting import REGEX,LAST,COUNT
def stack(s,name):
    lines=s.splitlines()
    if name not in [x.strip() for x in lines[:5]]:return 0
    m=re.search(r'(?m)^[^\n:：]{1,22}[:：]\s*([0-9,]+)\s*/\s*[0-9,]+',s)
    return int(m[1].replace(',','')) if m else 0
def grid(start,end,n,m):
    x,y=start;X,Y=end
    if not 1<=n<=24 or not 1<=m<=24 or X-x<12*(n-1) or Y-y<12*(m-1):raise ValueError('請確認欄列及首末格座標')
    return [(round(x+i*(X-x)/max(1,n-1)),round(y+j*(Y-y)/max(1,m-1))) for j in range(m) for i in reversed(range(n))]
def bright(im,pt,r,threshold,rh=None):
    x,y=pt; good=0;rh=rh or r
    for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
        dist=r if a else rh;span=rh if a else r
        vals=[max(sum(im.getpixel((x+a*d+b*t,y+b*d+a*t))[:3])/3 for d in range(dist-3,dist+1)) for t in range(-span//2,span//2)]
        good+=sorted(vals)[len(vals)//2]>=threshold
    return good>=3
def process(steps,io,dry):
    last={}
    for j,original in enumerate(steps,1):
        s=dict(original)
        mode=s.get('mode',REGEX)
        tab=s['tab']
        number=s.get('step_number',j)
        previous=last.pop(tab,{})
        if mode==LAST:
            if dry:
                io.log(f'步驟 {number} / {tab} 試掃未消耗通貨，沒有成功紀錄，略過')
                continue
            if not previous:
                io.log(f'步驟 {number} / {tab} 上一步無成功項目，略過')
                continue
            s['_previous']=previous
        s['_save']=any(x.get('mode')==LAST for x in steps[j:] if x.get('step_number')==number+1 and x['tab']==tab) if 'step_number' in s else j<len(steps) and steps[j].get('mode')==LAST
        s['_done']={}
        last[tab]=s['_done']
        io.log(f'步驟 {s.get("step_number",j)}  {s["currency"]}  /  {s["tab"]}')
        used=0
        no_progress=0
        io.prepare(s,dry)
        if s.get('special') in ('移動物品','鑄匠台'):
            io.special_step(s,io.scan(s),dry)
            continue
        for rnd in range(1,s['rounds']+2):
            targets=io.scan(s)
            io.log(f'第 {rnd} 次掃描　{len(targets)} 格　已用 {used}/{s["cap"] or "無上限"}')
            if not targets:
                io.log(f'{tab} ｜ 本頁無符合目標，繼續流程' if rnd==1 else f'{tab} ｜ 本頁已完成')
                break
            if dry:break
            if mode!=REGEX and s['cap'] and len(targets)>s['cap']:
                io.log('本步只處理用量上限內的項目')
            if rnd>s['rounds']:raise RuntimeError('仍有高亮，已達輪數上限')
            if s['cap'] and used>=s['cap']:raise RuntimeError('本輪超過剩餘預算，未進入下一步')
            if s['cap']:targets=targets[:s['cap']-used]
            initial=used
            planned=len(targets)
            if hasattr(io,'apply_round'):
                while targets:
                    result=io.apply_round(s,targets)
                    n,spent=result if isinstance(result,tuple) else (result,result)
                    if not (0<n<=len(targets) and 0<=spent<=n):raise RuntimeError('通貨用量核對失敗')
                    used+=spent
                    targets=targets[n:]
            else:
                for pt in targets:
                    if io.apply(s,pt):used+=1
            if mode!=REGEX:break
            io.log(f'第 {rnd} 輪已點完 {planned} 格，實耗 {used-initial} 顆，重新掃描')
            no_progress=no_progress+1 if used==initial else 0
            if no_progress>=3:raise RuntimeError('連續 3 輪未消耗通貨，請確認搜尋條件')
            io.check(s)
