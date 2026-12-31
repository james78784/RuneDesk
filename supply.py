"""Run-local inventory. A transfer is accepted only after balancing both sides."""
from engine import stack
from currencies import validate,estimate,capacity
import targeting

class Supply:
    def __init__(self,io):
        self.io=io
        self.name=None
        self.stacks={}
        self.new=set()
        self.used={}
        self.source_left=None

    def fail(self,reason):
        raise RuntimeError(f'{self.name} ｜ {reason} ｜ 已確認使用 {self.used.get(self.name,0)} 顆，未進入下一步')

    def retry(self):
        if hasattr(self.io,'wait'):self.io.wait(.18)

    def select(self,cur):
        if self.name==cur:return
        self.name=cur
        self.source_left=None
        self.new.clear()
        self.stacks={}
        # Existing inventory is not a fresh withdrawal. Read it lazily.
        self.existing=list(self.io.bag_cells())

    def find_existing(self):
        while self.existing and not self.stacks:
            p=self.existing.pop(0)
            for i in range(3):
                raw=self.io.read(p)
                if raw and raw.startswith(('物品種類:', '物品種類：','Item Class:')):break
                self.retry()
            else:self.fail('原有背包格無法讀取，請確認搜尋欄已失焦')
            count=stack(raw,self.name)
            if count:
                self.stacks[p]=count
                self.io.log(f'{self.name} ｜ 優先使用原有堆疊 {count} 顆')
            elif self.name in raw.splitlines()[:5]:self.fail('堆疊數量無法確認')

    def prepare(self,s):
        at_bank=self.change(s['currency'])
        self.select(s['currency'])
        self.find_existing()
        if not self.stacks:self.refill(s,restore=False,at_bank=at_bank)

    def open_bank(self,at_bank=False):
        io=self.io
        bank=io.d['bank']
        if not at_bank:
            io.switch(bank);io.search('')
        io.verify(bank)
        return validate(io.d['shared'],bank,io.frame())[self.name]

    def refill(self,s,restore=True,at_bank=False):
        io=self.io
        src=self.open_bank(at_bank)
        occupied=set(io.bag_cells())
        if len(occupied)>=60:self.fail('背包沒有空格')
        io.verify(io.d['bank'])
        for attempt in range(3):
            raw=io.read(src)
            count=stack(raw,self.name)
            if count:break
            self.retry()
        else:self.fail('通貨已用光或來源格無法讀取' if not raw else '來源名稱或數量不符')
        sizes=estimate(self.name,count,60-len(occupied))
        moved=sum(sizes)
        left=count-moved
        io.ctrl_click(src,'right')
        for attempt in range(3):
            io.verify(io.d['bank'])
            raw=io.read(src)
            if (left==0 and not raw) or (left>0 and stack(raw,self.name)==left):break
            self.retry()
        else:self.fail(f'來源扣量不符，原有 {count}、預計取 {moved}，未重按')
        for attempt in range(3):
            now=io.bag_cells()
            new=[p for p in now if p not in occupied]
            if occupied.issubset(now) and len(new)==len(sizes):break
            self.retry()
        else:self.fail(f'取出 {moved} 顆，背包核對到 {len(new)} 格，預期 {len(sizes)} 格')
        self.source_left=left
        self.stacks=dict(zip(new,sizes))
        self.new=set(new)
        io.log(f'{self.name} ｜ 來源 {count}，Ctrl＋右鍵取 {moved}，每堆 {capacity(self.name)}，共 {len(new)} 堆，末堆 {sizes[-1]}')
        if restore:
            io.switch(s['tab']);io.search(targeting.query(s));io.verify(s['tab'])

    def acquire(self,s):
        self.select(s['currency'])
        self.find_existing()
        if not self.stacks:self.refill(s)
        if not self.stacks:self.fail('通貨已用光')
        p=next(iter(self.stacks))
        return p,self.stacks[p]

    def reserve_round(self,s,targets):
        """Reserve the entire page, including confirmed currency-tab stock."""
        p,_=self.acquire(s)
        # Only inventory present before the initial withdrawal lacks a ledger.
        # Inspect it lazily when more units than already tracked are needed.
        while self.existing and sum(self.stacks.values())<targets:
            slot=self.existing.pop(0)
            text=self.io.read(slot)
            if not text.startswith(('物品種類:', '物品種類：','Item Class:')):
                self.fail('原有背包格讀取失敗')
            amount=stack(text,self.name)
            if amount:self.stacks[slot]=amount
            elif self.name in text.splitlines()[:5]:self.fail('原有通貨堆疊數量不明')
        bag_total=sum(self.stacks.values())
        if bag_total<targets and self.source_left is None:
            self.source_left=self.bank_count(s)
        available=bag_total+(self.source_left or 0)
        if available<targets:
            self.fail(f'本輪需 {targets} 顆，背包及通貨頁合計僅 {available} 顆，尚未點擊')
        return p,targets

    def bank_count(self,s):
        src=self.open_bank()
        readings=[]
        for attempt in range(3):
            raw=self.io.read(src)
            n=stack(raw,self.name)
            if n or not raw:
                if readings and readings[-1]==n:break
                readings.append(n)
            self.retry()
        else:self.fail('無法確認通貨頁餘量')
        self.io.switch(s['tab'])
        self.io.search(targeting.query(s))
        self.io.verify(s['tab'])
        return n

    def stack_snapshot(self):
        if not hasattr(self.io,'frame'):return {}
        frame=self.io.frame()
        if frame is None:return {}
        return {p:frame.crop((p[0]-22,p[1]-22,p[0]+22,p[1]+22)).convert('L')
                for p in self.stacks}

    def settle_round(self,s,clicks,reference,allow_miss):
        # The game chooses the next stack. Never assume a particular depletion order.
        import numpy as np
        io=self.io
        io.verify(s['tab'])
        occupied=set(io.bag_cells())
        remaining={p:n for p,n in self.stacks.items() if p in occupied}
        after=self.stack_snapshot() if reference else {}
        for p,old in list(remaining.items()):
            if p in after and p in reference:
                delta=np.abs(np.asarray(after[p],dtype=float)-np.asarray(reference[p],dtype=float))
                if (delta>28).sum()<5:continue
            for attempt in range(3):
                actual=stack(io.read(p),self.name)
                if 0<actual<=old:break
                self.retry()
            else:self.fail('整輪結束後無法確認通貨數量')
            remaining[p]=actual
        spent=sum(self.stacks.values())-sum(remaining.values())
        if spent<clicks and self.source_left:
            left=self.bank_count(s)
            if left>self.source_left:self.fail('通貨頁數量異常增加')
            spent+=self.source_left-left
            self.source_left=left
        if spent>clicks or (spent!=clicks and not allow_miss):
            self.fail(f'整輪點擊 {clicks} 次，實耗 {spent} 顆，數量不符')
        self.stacks=remaining
        self.new.intersection_update(remaining)
        self.used[self.name]=self.used.get(self.name,0)+spent
        io.log(f'{self.name} ｜ 本輪點擊 {clicks} 次，實耗 {spent} 顆，累計 {self.used[self.name]} 顆')
        return spent

    def confirm(self,p):
        expected=self.stacks[p]
        for attempt in range(3):
            raw=self.io.read(p)
            actual=stack(raw,self.name)
            if actual==expected:return
            self.retry()
        if not raw:self.fail(f'背包 {p} 連續 3 次讀不到物品，預期 {expected}')
        if not actual:
            reason='複製到搜尋文字或非物品內容' if not raw.startswith('物品種類') else '名稱不符或無堆疊資料'
            self.fail(f'背包 {p} {reason}，預期 {expected}')
        self.fail(f'背包 {p} 預期 {expected}，實讀 {actual}')

    def settle(self,p,clicks,allow_miss=False):
        before=self.stacks[p]
        if not 0<clicks<=before:self.fail('超出本堆可用數量')
        expected=before-clicks
        remaining=None
        for attempt in range(3):
            if expected==0 and p not in self.io.bag_cells():
                remaining=0
                break
            n=stack(self.io.read(p),self.name)
            if n and n==expected:
                remaining=n
                break
            if allow_miss and expected<n<=before and remaining==n:
                break
            remaining=n if allow_miss and expected<n<=before else None
            self.retry()
        else:self.fail(f'點擊 {clicks} 次，扣除數量不符或無法核實')
        spent=before-remaining
        if remaining:self.stacks[p]=remaining
        else:
            del self.stacks[p];self.new.discard(p)
        if spent!=clicks:
            self.io.log(f'{self.name} ｜ 送出 {clicks} 次，實耗 {spent} 顆，整輪後再檢查高亮')
        clicks=spent
        self.used[self.name]=self.used.get(self.name,0)+clicks
        self.io.log(f'{self.name} ｜ 累計使用 {self.used[self.name]} 顆，背包剩 {sum(self.stacks.values())} 顆')

        if not self.stacks and self.source_left==0:
            self.fail('通貨已用光，背包與來源皆為 0')

        return spent

    def change(self,next_name):
        if self.name is None or self.name==next_name:return False
        io=self.io
        if not io.bag_cells():
            io.log(f'{self.name} ｜ 背包已空，略過退回')
            self.name=None;self.new.clear();self.stacks.clear();self.existing=[]
            return False
        self.find_existing()
        returned=False
        if self.stacks:
            src=self.open_bank()
            occupied=set(io.bag_cells())
            known=set(self.stacks)
            if not known<=occupied:self.fail('退回前背包位置變動')
            p=next(iter(self.stacks))
            raw=io.read(src)
            before=stack(raw,self.name)
            if raw and not before:self.fail('退回前來源格不符')
            if self.source_left is not None and self.source_left!=before:
                self.fail('退回前來源數量改變')
            io.verify(io.d['bank'])
            self.confirm(p)
            expected=sum(self.stacks.values())
            io.ctrl_click(p,'right')
            # Retry only observations. A second click could act on another item.
            for _ in range(3):
                io.verify(io.d['bank'])
                now=set(io.bag_cells())
                removed=occupied-now
                added=stack(io.read(src),self.name)-before
                extra=len(removed-known)
                if (now<=occupied and known<=removed and removed-known<=set(self.existing)
                        and expected+extra<=added<=expected+extra*capacity(self.name)):
                    break
                self.retry()
            else:self.fail(f'整批退回未確認，預計至少 {expected}，倉庫增加 {added}，未重按')
            # Existing mixed inventory may contain more stacks missed by a partial transfer.
            for pos in self.existing:
                if pos in now:
                    raw=io.read(pos)
                    if not raw.startswith(('物品種類:', '物品種類：','Item Class:')):
                        self.fail('無法確認剩餘背包格')
                    if stack(raw,self.name) or self.name in raw.splitlines()[:5]:
                        self.fail('仍有同名通貨未退回')
            io.log(f'{self.name} ｜ Ctrl＋右鍵一次退回 {added} 顆，共 {len(removed)} 堆')
            returned=True
        self.name=None;self.new.clear();self.stacks.clear();self.existing=[]
        return returned
