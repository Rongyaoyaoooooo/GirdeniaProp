import struct
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from fontTools.ttLib import TTFont

def extra(src,face,chars,existing):
 u=lambda p:struct.unpack_from('>I',src,p)[0]
 t=u(32);w=u(36);c=u(40);m=u(c+8)
 cw,ch,sz,np,fmt,nx,ny,sw,sh,base=struct.unpack_from('>BB2xIH5HI',src,t)
 assert fmt==2 and sw==sh==256 and base+np*sz==w-8 and m and u(m+8)==0
 count=struct.unpack_from('>H',src,w+2)[0]+1
 tbl=dict(struct.iter_unpack('>HH',src[m+14:m+14+4*struct.unpack_from('>H',src,m+12)[0]]))
 widths=bytearray(src[w+8:w+8+count*3])
 additions=sorted(set(chars)-existing-set('\n\r\t'))
 with TTFont(str(face)) as tt:assert not [x for x in additions if ord(x) not in tt.getBestCmap() and x not in '©']
 pages=(count+len(additions)+nx*ny-1)//(nx*ny)
 out=bytearray(src[:w-8])+bytearray(sz*(pages-np))
 font=ImageFont.truetype(str(face),(ch-5)*4)
 for ix,s in enumerate(additions,count):
  assert ord(s)>126
  glyph=Image.new('L',(cw*6,ch*6));ImageDraw.Draw(glyph).text((cw*3,ch*3),s,font=font if s!='©' else ImageFont.truetype('C:/Windows/Fonts/arial.ttf',(ch-5)*4),anchor='mm',fill=255)
  assert glyph.getbbox(),s
  glyph=glyph.crop(glyph.getbbox());glyph.thumbnail(((cw-5)*4,(ch-6)*4),Image.Resampling.LANCZOS)
  im=Image.new('L',(cw*4,ch*4))
  im.paste(glyph,((cw*4-glyph.width)//2,(ch*4-glyph.height)//2))
  a=im.filter(ImageFilter.MaxFilter(15 if cw==26 else 23)).resize((cw,ch),Image.Resampling.LANCZOS)
  k=im.resize((cw,ch),Image.Resampling.LANCZOS)
  page,cell=divmod(ix,nx*ny)
  for y in range(ch):
   for x in range(cw):
    xx=1+cell%nx*(cw+1)+x;yy=1+cell//nx*(ch+1)+y
    pos=base+page*sz+((yy//4)*(sw//8)+xx//8)*32+yy%4*8+xx%8
    v=(k.getpixel((x,y))+8)//17
    out[pos]=max(v,(a.getpixel((x,y))+8)//17)<<4|v
  tbl[ord(s)]=ix
  widths+=bytes([0,cw,cw])
 def put(p,v):struct.pack_into('>I',out,p,v)
 def pad():out.extend(bytes(-len(out)%4))
 put(t-4,len(out)-t+8);struct.pack_into('>H',out,t+8,pages)
 wn=len(out)+8;put(36,wn)
 out+=b'CWDH'+bytes(4)+struct.pack('>HHI',0,count+len(additions)-1,0)+widths;pad()
 put(wn-4,len(out)-wn+8)
 cn=len(out)+8;put(40,cn)
 out+=src[c-8:m-8];mn=len(out)+8;put(cn+8,mn)
 out+=src[m-8:m+12]+struct.pack('>H',len(tbl))
 for i,k in sorted(tbl.items()):out+=struct.pack('>HH',i,k)
 pad();put(mn-4,len(out)-mn+8);put(8,len(out))
 print('extra',cw,len(additions),'pages',pages)
 return out
