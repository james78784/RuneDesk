import re

def submit(old,new,keyboard,clip,guard,wait):
    before,after=str(old),str(new)
    if not all(re.fullmatch('[1-9][0-9]{0,8}',s) for s in (before,after)) or int(after)>=int(before):
        raise ValueError('價格須為正整數且低於原價')
    def hot(key):
        guard()
        keyboard.hotkey('ctrl',key)
    def read():
        hot('a')
        wait('select')
        clip.copy('')
        hot('c')
        wait('copy')
        return clip.paste()
    if read()!=before:raise RuntimeError('原價不符，未送出，請按 Esc')
    hot('a')
    wait('before')
    clip.copy(after)
    if clip.paste()!=after:raise RuntimeError('剪貼簿不符，未送出，請按 Esc')
    hot('v')
    wait('after')
    if read()!=after:raise RuntimeError('價格欄未讀回正確半形數字，未送出，請按 Esc')
    guard()
    keyboard.press('enter')
    wait('settle')
