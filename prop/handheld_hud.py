from hashlib import sha256
import struct
def handheld_hud(src):
 if sha256(src).hexdigest()!='076d03683f8d4f8de3bbf0551383d921f213abc190085538c242c38fa996b0ad':
  raise ValueError("Requires the original E1 gameScene.arc")
 b=bytearray(src)
 for p,name,dx,dy in [(0x1328,'N_areaZanki_00',5,0),(0x1dfc,'N_areaCoin_00',5,-4),(0x24c8,'N_areaScore_00',-7,0),(0x2608,'N_time_00',-2,0)]:
  if b[p+12:p+28].split(bytes(1))[0].decode()!=name:
   raise ValueError("Unexpected HUD pane")
  x,y=struct.unpack_from('>ff',b,p+36)
  struct.pack_into('>ff',b,p+36,x+dx,y+dy)
  struct.pack_into('>ff',b,p+60,1.10,1.10)
 return b
