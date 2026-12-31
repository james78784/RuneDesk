import hashlib,os,pathlib,subprocess,sys,zipfile,tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
run=lambda *args,**kw:subprocess.run(args,check=True,**kw)
if not Path('uv.exe').exists():
 with tempfile.TemporaryDirectory() as tmp:
    run(sys.executable,'-m','pip','download','--platform','win_amd64','--only-binary=:all:','--no-deps','uv==0.8.22','-d',tmp)
    whl=next(Path(tmp).glob('uv-*.whl'))
    if hashlib.sha256(whl.read_bytes()).hexdigest()!='cda349c9ea53644d8d9ceae30db71616b733eb5330375ab4259765aef494b74e':raise RuntimeError('uv checksum')
    with zipfile.ZipFile(whl) as z:Path('uv.exe').write_bytes(z.read(next(n for n in z.namelist() if n.endswith('/uv.exe'))))
with zipfile.ZipFile('app.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for n in Path('manifest.txt').read_text().splitlines():
    p=Path('.')/n
    if p.suffix=='.py':compile(p.read_bytes(),n,'exec')
    z.write(p,n)
 for n in ['uv.exe','LICENSE-MIT','LICENSE-APACHE']:z.write(n)
run('go','test','-buildvcs=false','.')
run('go','build','-buildvcs=false','-ldflags=-H windowsgui -s -w','-o','RuneDesk.exe','.',env=dict(os.environ,GOOS='windows',GOARCH='amd64'))
with zipfile.ZipFile('RuneDesk_Beta_v1.0_Win64.zip','w') as z:z.write('RuneDesk.exe')
