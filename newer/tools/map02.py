from pathlib import Path
import struct,re
from lh import decode
from layout import encode
Path('test02').mkdir(exist_ok=True)
b=bytearray(decode(Path('source/files/Layout/MapHUD.arc.LH').read_bytes()))
changes={'HideableHeader':64,'ItemsButtonInfo':-52,'MenuButtonInfo':-52,'LeftContainer':48}
for m in re.finditer(rb'(?:pan|pic|txt|wnd)1',b):
 p=m.start();k=b[p+12:p+28].split(bytes(1))[0].decode('ascii')
 if k in changes:
  struct.pack_into('>f',b,p+36,struct.unpack_from('>f',b,p+36)[0]+changes.pop(k))
assert not changes
a=encode(bytes(b), True).ljust(34576,bytes(1))
assert decode(a)==b
Path('test02/MapHUD.arc.LH').write_bytes(a)
