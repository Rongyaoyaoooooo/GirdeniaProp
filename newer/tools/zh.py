from pathlib import Path
import struct,json,sys,zipfile,re,hashlib
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from fontTools.ttLib import TTFont
w=Path('../Wii-DDS-local')
g=Path('repo/prop')
f=Path('source/files')
r=f/'NewerRes'
out=Path('work/zh')
face=Path('../华康海报体w12.ttf')
def write(p,b):
 q=out/p;q.parent.mkdir(exist_ok=True,parents=True);q.write_bytes(b)
def lines(n):return Path('tools',n+'.zh').read_text(encoding='utf8').splitlines()
s=(g/'build_zh.py').read_text()
exec('def msgs(root):'+s.split('def msgs(root):')[1].split('a,c=')[0])
exec('def glyphs(b):'+s.split('def glyphs(b):')[1].split('import zipfile')[0])
us=Path('files/US/EngUS')
a=msgs(w/'E1'/us);m=msgs(Path('source')/us);cn=msgs(w/'tilt55/qa/check6/overlay'/us)
exec('def controls(b):'+s.split('def controls(b):')[1].split('texts=')[0])
over={int(x.split(' ',1)[0],16):x.split(' ',1)[1].replace('/','\n') for x in lines('menu')}
result={}
for k,v in m.items():
 if k in over:
  if '|' in over[k]:v=encode(over[k],v)
  else:
   assert k in (0x12c02,0x12d05) or not controls(v),hex(k)
   v=over[k].encode('utf-16be')+bytes(2)
 elif v==a.get(k) or plain(v).strip() and k in cn and controls(v)==controls(cn[k]):v=cn[k]
 elif plain(v).strip():print('REVIEW',hex(k),repr(plain(v)))
 result[k]=v
arc=bytearray((f/'US/EngUS/Message/Message.arc').read_bytes())
d=arc.index(b'DAT1')+8;end=arc.index(b'MID1');blob=bytearray(2)
for i,v in enumerate(result.values()):
 struct.pack_into('>I',arc,96+48+i*8,len(blob))
 blob+=v
assert len(blob)<=end-d
arc[d:end]=blob.ljust(end-d,b'\0')
write(us/'Message/Message.arc',arc)
assert msgs(out/us)==result
text=''.join(map(plain,result.values()))
b=(r/'Messages.bin').read_bytes()
titles=lines('messages');assert len(titles)==struct.unpack_from('>I',b)[0]
raw=bytearray(b[:4+12*len(titles)])
for i,line in enumerate(titles):
 title,body=line.split('|')
 body=body.split('/')
 assert len(body)<=7
 body='\n'*((7-len(body))//2)+'\n'.join(' '*max(0,18-len(z.strip()))+z.strip() for z in body)
 for j,z in enumerate([title,body]):
  text+=z
  struct.pack_into('>I',raw,8+i*12+4*j,len(raw))
  raw+=z.encode('utf-16be')+bytes(2)
write('files/NewerRes/Messages.bin',raw)
b=(r/'LevelInfo.bin').read_bytes()
def u(p):return struct.unpack_from('>I',b,p)[0]
levels=lines('levels')
assert len(levels)==u(4)
mapping={}
for j,line in enumerate(levels):
 names=line.split('|');start=u(8+4*j)
 assert u(start)==len(names),(j,len(names),u(start))
 for i,name in enumerate(names):
  p=start+4+i*12;off=u(p+8);n=b[p+4];orig=bytes((x+0x30)%256 for x in b[off:off+n]).decode('ascii')
  assert len(name)<=len(orig)
  mapping[orig]=name;text+=name
staff=(r/'NewerStaffRoll.bin').read_bytes()
i=0
while i<len(staff):
 n=staff[i];assert n>=2
 if staff[i+1]==7:print('credit',staff[i+4:i+n].split(b'\0')[0])
 i+=n
print('texts',len(result),len(raw),len(mapping),len(set(text)))
Path('work/names.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=1),encoding='utf8')
Path('work/menu.json').write_text(json.dumps({hex(k):plain(v) for k,v in result.items()},ensure_ascii=False,indent=1),encoding='utf8')

from fonts import extra
from layout import patch
text+=patch()
credits="制作人 导演 助理导演 首席程序设计 世界地图程序 角色程序 系统程序 工具程序 程序特别鸣谢 首席设计 关卡设计 奖励房设计 关卡测试 关卡质量保证 关卡特别鸣谢 美术总监 地形美术 角色重绘 角色动画 三维建模 界面设计 界面实现 世界地图设计 地图地形 地图装饰与动画 音乐总监 作曲 编曲 音效制作 开场动画 片尾名单 早期过场 总体质量保证 外部测试 宣传负责人 宣传协助 网站设计 致谢 特别鸣谢 衷心感谢 还有".split()
i=0
while i<len(staff):
 n=staff[i]
 if staff[i+1]==7:
  k=staff[i+4:i+n].split(b'\0')[0].decode()
  mapping[k]=credits.pop(0)
 i+=n
assert not credits
mapping['You, for playing.']='感谢游玩的你！'
mapping.update(dict(x.split('|') for x in lines('extra')))
# Keep control words and artwork intact in completion messages.
blob=(r/'DLCodeUS_1.bin').read_bytes()[0x5cf88:0x5d300].decode('utf-16be')
done=[i for i in blob.split('\0') if i]
assert len(done)==7
for old,zh in zip(done,[
 '已集齐所有*星星币！\n','已找到所有*出口！\n','已全部完成！\n',
 '已集齐进入特别世界\n所需的*星星币！','已集齐游戏中所有的*星星币！',
 '已找到游戏中的所有*出口！','恭喜你完成全部挑战！\n\n还有新的冒险在等你。\n请在星星币菜单试试\n同时按下*、*和*。']):
 icons=re.findall(r'\x0b..',old)
 assert len(icons)==zh.count('*')
 for icon in icons:zh=zh.replace('*',icon,1)
 mapping[old]=zh
text+=re.sub(r'\x0b..','',''.join(mapping.values()))
Path('work/names.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=1),encoding='utf8')
for p in (w/'tilt55/qa/check6/overlay'/us/'Font').glob('*'):
 buf=p.read_bytes()
 if 'MessageFont' in p.name or 'marioFont' in p.name:
  buf=extra(buf,face,{x for x in text if ord(x)>126},glyphs(buf))
  assert not {x for x in text if ord(x)>126}-glyphs(buf)
 write(us/'Font'/p.name,buf)
print('verified')
