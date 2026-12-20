from pathlib import Path
import hashlib,zipfile,json
s=Path('source');out=Path('test08');out.mkdir(exist_ok=True)
zh=Path('work/zh')
common=Path('../Wii-DDS-local/tilt55/qa/check6/overlay')
e1=Path('../Wii-DDS-local/E1')
for a in common.glob('files/US/EngUS/Layout/*/*.arc'):
 p=a.relative_to(common)
 if (s/p).read_bytes()==(e1/p).read_bytes():
  b=zh/p;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(a.read_bytes())
paths={p.relative_to(s).as_posix():p for folder in [s/'files',s/'sys'] for p in folder.rglob('*') if p.is_file()}
assert len(paths)==len(set(n.lower() for n in paths))
over={p.relative_to(zh).as_posix():p for p in zh.rglob('*') if p.is_file()}
assert over.keys()<=paths.keys()
over['files/Layout/MapHUD.arc.LH']=Path('test02/MapHUD.arc.LH')
over.update({p.relative_to(Path('test05/overlay')).as_posix():p for p in (Path('test05/overlay')).rglob('*') if p.is_file()})
for path in Path('test07/overlay').rglob('*'):
 if path.is_file():
  key=path.relative_to('test07/overlay').as_posix()
  assert path.stat().st_size==over.get(key,paths[key]).stat().st_size
  over[key]=path
paths.update(over)
with zipfile.ZipFile(out/'import.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for n,p in sorted(paths.items()):z.write(p,n)
with zipfile.ZipFile(out/'import.zip') as z:
 assert z.testzip()==None
 for n in ['sys/main.dol','sys/boot.bin','sys/fst.bin','files/NewerRes/DLCodeUS_1.bin','files/NewerRes/LevelInfo.bin',*over]:
  assert z.read(n)==paths[n].read_bytes()
 print('entries',len(paths),'overlays',len(over),'bytes',sum(x.file_size for x in z.infolist()))
 print(hashlib.file_digest((out/'import.zip').open('rb'),'sha256').hexdigest())
