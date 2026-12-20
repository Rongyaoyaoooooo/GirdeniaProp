from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from shutil import copyfile
rel='files/US/Layout/openingTitle/openingTitle.arc'
data=(Path('test12/overlay')/rel).read_bytes()
with ZipFile('test08/import.zip') as src,ZipFile('test12/import.zip','w',ZIP_DEFLATED,compresslevel=1) as dst:
 for n in src.namelist():
  b=src.read(n)
  if n==rel:
   assert len(b)==len(data) and b==(Path('source')/n).read_bytes()
   b=data
  dst.writestr(n,b)
with ZipFile('test12/import.zip') as z,ZipFile('test08/import.zip') as src:
 assert z.testzip() is None
 assert [(f.filename,f.file_size) for f in z.infolist()]==[(f.filename,f.file_size) for f in src.infolist()]
 assert [f.filename for f in z.infolist() if src.getinfo(f.filename).CRC!=f.CRC]==[rel]
 print(len(z.namelist()),'entries verified')
