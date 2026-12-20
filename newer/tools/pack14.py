from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from shutil import copyfile
out=Path('test19')
overlay=Path('test14/overlay')
over={p.relative_to(overlay).as_posix():p.read_bytes() for p in overlay.rglob('*') if p.is_file()}
with ZipFile('test12/import.zip') as src,ZipFile(out/'import.zip','w',ZIP_DEFLATED,compresslevel=1) as dst:
 for n in src.namelist():
  b=over[n] if n in over else src.read(n)
  assert len(b)==src.getinfo(n).file_size
  dst.writestr(n,b)
with ZipFile(out/'import.zip') as z,ZipFile('test12/import.zip') as src:
 assert z.testzip() is None and src.namelist()==z.namelist()
 assert all(z.read(n)==x for n,x in over.items())
 print(len(z.namelist()),'entries verified')
