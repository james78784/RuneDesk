import re
from decimal import Decimal, ROUND_CEILING
def quote(s,p,minus=False):
    if not re.fullmatch(r'\d{1,2}(?:\.\d{1,3})?',p) or Decimal(p)<=0:
        raise ValueError('降幅須大於 0 且小於 100，最多三位小數')
    lines=s.strip().splitlines()
    if len(lines)<4 or not re.match(r'^(物品種類|Item Class)[:：]',lines[0]):return
    m=re.fullmatch(r'(?:備註|Note)[:：]\s*~(?:b/o|price)\s+([1-9]\d{0,8})\s+(divine|exalted|chaos|regal|alch|vaal|annul|mirror)',lines[-1].strip())
    if not m or sum('~' in l for l in lines)!=1:return
    old=int(m[1])
    new=int((old*(100-Decimal(p))/100).to_integral_value(rounding=ROUND_CEILING))
    if minus and new==old and old>1:new=old-1
    return old,new,m[2]
