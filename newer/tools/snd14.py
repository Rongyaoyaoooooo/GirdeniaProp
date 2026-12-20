from pathlib import Path
import re,struct
b=Path('source/files/Sound/wii_mj2d_sound.brsar').read_bytes()
def u(p):return struct.unpack_from('>I',b,p)[0]
info=u(24)+8;sym=u(16)+8
def ref(p):return info+u(p+4)
sounds={}
for i in range(u(ref(info))):
 t=ref(ref(info)+4+i*8)
 if u(t)>100000:continue
 n=sym+u(sym+u(sym)+4+4*u(t));name=b[n:b.index(0,n)].decode()
 if name.startswith('SE_VOC_'):sounds[i]=name
if __name__=='__main__':
 for i,name in sounds.items():
  if 'CS_' in name or 'MAP' in name: print(hex(i),name)
