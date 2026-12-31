"""Only disk-backed previews are cached. In-memory captures stay in memory."""
from pathlib import Path
import os
import re
import shutil

BASE = Path(__file__).resolve().parent
GROUPS = {'shop': '商店降價', 'preview': '製作流程', 'tab': '頁籤辨識',
          'legacy': '舊版倉庫助手'}

def folder(group=None, base=BASE):
    dest = base / '快取'
    if group is not None:
        dest /= GROUPS[group]
    dest.mkdir(parents=True, exist_ok=True)
    return dest

def shot(group, number, base=BASE):
    return folder(group, base) / f'{group}-{int(number)}.png'

def move_old(src, dest):
    # Reserve the target exclusively, including when OneDrive is syncing.
    i = 0
    while True:
        candidate = dest.with_name(f'{dest.stem}-舊版{i}.png') if i else dest
        try:
            target = candidate.open('xb')
        except FileExistsError:
            i += 1
            continue
        try:
            with target, src.open('rb') as stream:
                shutil.copyfileobj(stream, target)
        except OSError:
            candidate.unlink(missing_ok=True)
            raise
        src.unlink()
        return

def migrate(base=BASE, local=None):
    if local is None and os.getenv('LOCALAPPDATA'):
        local = Path(os.environ['LOCALAPPDATA'])
    entries = []
    for src in base.iterdir():
        m = re.fullmatch(r'(shop|preview|tab)-[0-9]+\.png', src.name)
        if m:
            entries.append((src, m[1]))
    if local:
        entries.append((local/'RuneDesk'/'preview.png','legacy'))
    errors = []
    for src, group in entries:
        try:
            if src.is_file() and not src.is_symlink():
                move_old(src, folder(group, base)/src.name)
        except OSError as exc:
            errors.append(str(exc))
    return errors
