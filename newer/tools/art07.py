from pathlib import Path
import sys,struct,hashlib,re
sys.path.insert(0,'../GirdeniaProp/prop')
import controller_art as c
from lh import decode
from layout import encode
out=Path('test07/overlay')
def put(n,b):
 f=out/n
 f.parent.mkdir(parents=True,exist_ok=True)
 assert len(b)==(Path('work/zh' if n.endswith('.brfnt') else 'source')/n).stat().st_size or n.endswith('arc.LH')
 f.write_bytes(b)
def panes(b):
 for m in re.finditer(rb'(?:pan|pic|txt|wnd)1',b):
  p=m.start()
  yield p,b[p+12:p+28].split(bytes(1))[0].decode('ascii')
def shift(b,p,dx,dy):
 x,y=struct.unpack_from('>2f',b,p+36)
 struct.pack_into('>2f',b,p+36,x+dx,y+dy)
n='files/Layout/corseSelectMenu/corseSelectMenu.arc'
b=bytearray((Path('source')/n).read_bytes())
assert hashlib.sha256(b).hexdigest()=='18588a60f90f19efe980760ad74e33c7db144fe903c91f7b5b69ac566295b03f'
for p,k in panes(b):
 if k=='P_SBBase_04':shift(b,p,2048,0)
 if k in ('P_SBBase_01','P_SBBase_02','P_SBBase_03'):shift(b,p,0,-35)
 if k in ('BaseLeft','BaseMiddle','BaseRight'):struct.pack_into('>f',b,p+72,266)
 if k=='N_back':shift(b,p,0,35)
for m in re.finditer(b'N_back'+bytes(14),b[:b.index(b'RLYT')]):
 p=m.start()
 assert b[p+32:p+36]==b'RLPA' and b[p+44:p+47]==bytes([0,1,2])
 for i in range(struct.unpack_from('>H',b,p+48)[0]):
  q=p+60+i*12
  struct.pack_into('>f',b,q,struct.unpack_from('>f',b,q)[0]+35)
put(n,b)
b=bytearray(decode(Path('source/files/Layout/MapHUD.arc.LH').read_bytes()))
for p,k in panes(b):
 if k=='HideableHeader':shift(b,p,49,0)
 if k=='LeftContainer':shift(b,p,48,0)
 if k in ('MenuButtonInfo','ItemsButtonInfo'):shift(b,p,-52,0)
a=encode(bytes(b),True).ljust(34576,bytes(1))
assert len(a)==34576 and decode(a)==b
put('files/Layout/MapHUD.arc.LH',a)
n='files/US/EngUS/Font/'+c.FONT
b=(Path('work/zh')/n).read_bytes()
i=b.index(b'TGLP')
assert b[i+8:i+28]==bytes.fromhex('20201a2000020000000200050007000701000100')
code=Path('../GirdeniaProp/prop/controller_art.py').read_text().replace('b351d84d9a9e717eb40d170cabb6c4948995ff62f400ffcb7f99f689662744de','0981cbff7d0f3d43f29329247989f31b0231bd1850d4b27159d6c5cedb67e8b0')
exec(code,c.__dict__)
put(n,c.picture_font(b))
for n,k in c.PATHS.items():
 b=(Path('source')/n).read_bytes()
 h=hashlib.sha256(b).hexdigest()
 assert h[:16] in ['be4902e391bb8486','a2ebb875452fa8f6','488324627d6e4802','9de7b16009fb3f64','4d6f46a4a23e48fd','343c2ed842f7fe3a']
 c.HASH[k]=h
 put(n,c.patch(k,b))
 print(k,'OK')
