import struct,re
from pathlib import Path
def tracks(b,k):
 def u(p):return struct.unpack_from('>I',b,p)[0]
 for m in re.finditer(k.encode()+bytes(1),b[:b.index(b'RLYT')]):
  p=m.start()
  if b[p+20] not in range(1,5):continue
  for j in range(b[p+20]):
   t=p+u(p+24+4*j)
   if b[t:t+4]!=b'RLPA':continue
   for i in range(b[t+4]):
    a=t+u(t+8+4*i)
    assert b[a+2]==2
    for ix in range(int.from_bytes(b[a+4:a+6],'big')):
     q=a+u(a+8)+12*ix
     yield b[a+1],q,struct.unpack_from('>fff',b,q)
if __name__=='__main__':
 for f in ('fileSelectBase','dateFile'):
  b=Path('source/files/Layout/'+f+'/'+f+'.arc').read_bytes()
  for k in ['N_fileSelect_00','N_posFile1_00','N_posFile2_00','N_posFile3_00','N_dateFile_00','HeaderBG','FooterBG','N_titlePos_00','N_save','P_Shine_00','W_select_00']:
   a=list(tracks(b,k))
   if a:print(k, {i:sorted(set(round(v,1) for j,q,(_,v,_) in a if i==j))[:14] for i in set(x[0] for x in a)})
def layout(f):
 global b,panes
 path=Path('files/Layout')/f/(f+'.arc')
 b=bytearray(((Path('test05/overlay') if f=='fileSelectBase' else Path('source'))/path).read_bytes())
 panes={b[i+12:i+28].split(bytes(1))[0].decode():i for i in (m.start() for m in re.finditer(b'pan1|pic1|wnd1|txt1',b))}
 out=Path('test14/overlay')/path
 out.parent.mkdir(parents=True,exist_ok=True)
 return out
def setp(k,x,y,w=None,h=None,s=None):
 p=panes[k]
 struct.pack_into('>ff',b,p+36,x,y)
 if w is not None:struct.pack_into('>ff',b,p+68,w,h)
 if s is not None:struct.pack_into('>ff',b,p+60,s,s)
def tint(k,hi,lo):
 p=panes[k];b[p+76:p+92]=bytes.fromhex(hi*2+lo*2)
def hide(*keys):
 for k in keys:b[panes[k]+8]&=254
def make():
 out=layout('fileSelectBase')
 for i in range(3):
  k='N_posFile%d_00'%(i+1)
  setp(k,(i-1)*234,-40,210,254)
  for axis,q,(frame,value,slope) in tracks(b,k):
   if axis==1:struct.pack_into('>ff',b,q+4,-40,0)
 tint('HeaderBG','184aa2ff','112c68ff')
 tint('FooterBG','112c68ff','081e53ff')
 setp('HeaderBG',0,196,832,64)
 setp('T_title_00',-52,23,300,42,1)
 setp('FooterBG',0,-189,832,78)
 hide('FooterShadow')
 for axis,q,(_,v,_) in tracks(b,'FooterBG'):
  if axis==1:struct.pack_into('>f',b,q+4,v-19)
 out.write_bytes(b)
 out=layout('dateFile')
 setp('N_dateFile_00',0,0,210,254)
 for k,x,w in [('bgRight',103,20),('bgMiddle',0,189),('bgLeft',-101,16)]:
  setp(k,x,0,w,291)
  tint(k,'b9dbffff','77a6dfff')
 # Stretch only the middle of the original three-piece red panel.
 for k,x,w in [('bgLeftActive',-101,8),('bgMid1Active',-1,194),('bgRightActive',99,12)]:
  setp(k,x,0,w,267)
 setp('Picture_00',0,42,191,54)
 hide('bgMid2Active','bgHoleLeftAct','bgHoleMidAct','bgHoleRightAct')
 setp('T_worldNumber_01',0,42,250,40,.80)
 setp('T_fileNumber_01',0,97,184,38,1.07)
 b[panes['T_fileNumber_01']+84]=4
 for k,y in [('P_mario_00',-13),('StarCoinSymbol',-54),('ExitSymbol',-95)]:
  setp(k,-35,y,s=.84)
 setp('N_starIcon_00',-25,-116,s=.72)
 setp('N_NewFile_00',0,-14)
 setp('NewRing',0,0,102,102)
 setp('P_Shine_00',0,0,206,256)
 for k in ['W_shadow_00','W_select_00']:setp(k,0,0,210,255)
 for axis,q,(frame,value,slope) in tracks(b,'N_save'):
  if axis in (0,1):struct.pack_into('>f',b,q+4,value-186 if axis==0 else value+68)
 out.write_bytes(b)
if __name__=='__main__':make()
