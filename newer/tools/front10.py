from pathlib import Path
from PIL import Image
import struct
def tpl(name,p,out):
 b=Path('source/files/'+name).read_bytes()
 h,w,fmt,d=struct.unpack_from('>HHII',b,p+20)
 assert fmt in (5,6)
 data=bytearray()
 for y in range(h):
  for x in range(w):
   j=p+d+(y//4*((w+3)//4)+x//4)*(64 if fmt==6 else 32)+2*(y%4*4+x%4)
   if fmt==6: data.extend([b[j+1],b[j+32],b[j+33],b[j]])
   else:
    v=int.from_bytes(b[j:j+2],'big')
    if v&32768:data.extend([(v>>k&31)*255//31 for k in (10,5,0)]+[255])
    else:data.extend([(v>>k&15)*17 for k in (8,4,0)]+[(v>>12&7)*255//7])
 Image.frombytes('RGBA',(w,h),bytes(data)).save(out)
tpl('US/Layout/openingTitle/openingTitle.arc',6272,'work/base.png')
tpl('US/Layout/openingTitle/openingTitle.arc',1161408,'work/small.png')
for p in [66048,74496,86400,98432,106688,115584,123840]:
 tpl('Layout/stockItem/stockItem.arc',p,'work/i%d.png'%p)
tpl('US/Layout/openingTitle/openingTitle.arc',1192096,'work/tick.png')
tpl('Layout/stockItem/stockItem.arc',115584,'frontend/01-icon.png')
