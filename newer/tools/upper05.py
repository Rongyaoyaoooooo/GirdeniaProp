from pathlib import Path
from hashlib import sha256
import re,struct
out=Path("test05/overlay/files/Layout")
src=Path("source/files/Layout")
f=Path('../GirdeniaProp/prop/handheld_hud.py')
exec(f.read_text().replace('076d03683f8d4f8de3bbf0551383d921f213abc190085538c242c38fa996b0ad','8a6aafaa1c9c5f6b50604874d80c6036d8b02f585b79edd49ba6d67a0047c24e'))
for name in ['gameScene','fileSelectBase']:
 path=Path(name,name+'.arc')
 b=bytearray((src/path).read_bytes())
 if name=='gameScene':b=handheld_hud(b,dual=True)
 else:
  assert sha256(b).hexdigest()=='309e119fcc64a47d2d2ae45680ec6ec18806db24cb8717a27cf078cd5ccc81d4'
  hide={'P_copy_00','P_delete_00','T_copy_00','T_delete_01'}
  for r in re.finditer(rb'(?:pan|pic|txt|wnd)1',b):
   p=r.start();key=b[p+12:p+28].split(bytes(1))[0].decode('ascii')
   if key in hide:
    hide.remove(key);b[p+8]&=254;b[p+10]=0;struct.pack_into('>ff',b,p+60,0,0)
   if key=='N_titlePos_00':struct.pack_into('>f',b,p+36,0)
  assert not hide
 (out/name).mkdir(parents=True,exist_ok=True)
 (out/path).write_bytes(b)
