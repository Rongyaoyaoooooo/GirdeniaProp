from pathlib import Path
import struct
if not __debug__:
 raise RuntimeError('Do not disable assertions')
if any(Path(n).exists() for n in ('overlay','messages.json','import.zip')):
 raise FileExistsError('Use a clean working directory without prior outputs')
import argparse
parser=argparse.ArgumentParser(description='Build a local E1 import from two extracted discs')
parser.add_argument('e1',type=Path)
parser.add_argument('translated',type=Path)
parser.add_argument('--handheld',action='store_true',help='Enlarge stage, map and menu layouts for RG DDS')
parser.add_argument('--dual',action='store_true',help='Handheld layouts with only coins and time on the upper display')
parser.add_argument('--ui-font',type=Path,help='Optional local TTF for Chinese UI (Pillow and fontTools)')
args=parser.parse_args()
if args.dual:
 import controller_art
 args.handheld=True
e1=args.e1.resolve()
us=e1/'files/US/EngUS'
cn=args.translated.resolve()/'files/CN'
def msgs(root):
 b=(root/'Message/Message.arc').read_bytes()[96:]
 d=b.index(b'DAT1')+8
 m=b.index(b'MID1')+16
 out={}
 for i in range(int.from_bytes(b[40:42],'big')):
  id=struct.unpack_from('>I',b,m+4*i)[0]
  o=struct.unpack_from('>I',b,48+i*8)[0]+d
  j=o
  while b[j:j+2]!=b'\0\0':
   j+=b[j+2] if b[j:j+2]==b'\0\x1a' else 2
   assert j<m and j>o
  out[id]=b[o:j+2]
 return out
a,c=msgs(us),msgs(cn)
def glyphs(b):
 p=struct.unpack_from('>I',b,40)[0]
 r=set()
 while p:
  lo,hi,method,_,n=struct.unpack_from('>4HI',b,p)
  if method==0:r.update(range(lo,hi+1))
  elif method==1:r.update(i for i in range(lo,hi+1) if struct.unpack_from('>H',b,p+12+(i-lo)*2)[0]!=65535)
  elif method==2:r.update(struct.unpack_from('>H',b,p+14+i*4)[0] for i in range(struct.unpack_from('>H',b,p+12)[0]))
  else:raise ValueError(method)
  p=n
 return set(map(chr,r))
def plain(v):
 i=0;r=''
 while i<len(v)-2:
  if v[i:i+2]==b'\0\x1a':i+=v[i+2]
  else:r+=v[i:i+2].decode('utf-16be');i+=2
 return r

import zipfile,hashlib,json
assert hashlib.sha256((e1/'sys/main.dol').read_bytes()).hexdigest()=='166eb6b7cca21418e316a6cfbf1bfbf0a213eb8f6396d42126a1482bb764a955'
assert len(a)==495 and a.keys() <= c.keys()
def controls(b):
 j=0;o=[]
 while j<len(b)-2:
  if b[j:j+2]==b'\0\x1a':
   n=b[j+2];o.append(b[j:j+n]);j+=n
  else:j+=2
 return o
def encode(t,src):
 parts=t.split('|')
 assert len(parts)==len(controls(src))+1
 return b''.join(b+s.encode('utf-16-be') for b,s in zip([b'']+controls(src),parts))+b'\0\0'
texts={0x10d:'结束示范',0x201:'继续',0x210:'追加控制器',0x216:'请按新控制器的|',0x217:'|请按所有控制器的|',0x218:'请为所有玩家连接控制器',0x220:'拿起',0x22c:'| 使用物品',0x232:'世界',0x233:'世界 |',0x234:'世界 |',0x261:'推荐关卡 ||',0x3219:'要返回标题画面吗？',0x321a:'确定',0x321e:'冒险模式',0x321f:'对战模式',0x3220:'随着冒险模式的进行，\n对战模式可以玩的关卡会增加。',0x3221:'选择模式',0x6400:'得分',0x662e:'推荐关卡 ||',0x6802:'请按任意键',0x6b01:'之后还可以追加玩家',0x15f9003:'发生错误。请重新开始游戏。',0x23c:'|世界 ||',0x321d:'|世界 ||',0x12c05:'1UP气球击破'}
keep={0x650b,0x650c,0x6516}
out={}
fonts=[glyphs(f.read_bytes()) for f in (cn/'Font').glob('*.brfnt')]
for k,src in a.items():
 v=src if k in keep else encode(texts[k],src) if k in texts else c[k]
 assert controls(v)==controls(src),hex(k)
 assert not plain(src).strip() or plain(v).strip()
 missing=set(plain(v))-set.union(*fonts)-{'\n'}
 if missing:print(hex(k),missing)
 out[k]=v
assert not set(''.join(map(plain,out.values())))-set.union(*fonts)-{'\n'}
if args.dual:
 # The automatic key glyph can show keyboard X while the animation
 # points at handheld A. Both A and B are bound to jump in a stage.
 assert controls(out[0x12c02])==[bytes.fromhex('001a080100020000')]
 assert not set('按跳跃键发射！')-set.union(*fonts)
 out[0x12c02]='按跳跃键发射！'.encode('utf-16-be')+bytes(2)
 for mid in (0x12d00,0x12d05):
  key=bytes.fromhex('001a080100020100')
  assert controls(out[mid])==[key]
  assert not set('X或Y')-set.union(*fonts)
  out[mid]=out[mid].replace(key,'X或Y'.encode('utf-16-be'))
arc=bytearray((us/'Message/Message.arc').read_bytes())
start=arc.index(b'DAT1')+8
end=arc.index(b'MID1')
blob=bytearray(2)
for i,v in enumerate(out.values()):
 struct.pack_into('>I',arc,96+48+i*8,len(blob))
 blob+=v
assert len(blob)<=end-start
arc[start:end]=blob.ljust(end-start,b'\0')
dest=Path('overlay/files/US/EngUS')
def write(path,b):
 p=dest/path
 p.parent.mkdir(exist_ok=True,parents=True)
 p.write_bytes(b)
write('Message/Message.arc',arc)
assert msgs(dest)==out
for f in (cn/'Font').glob('*.brfnt'):
 data=f.read_bytes()
 if args.dual and f.name==controller_art.FONT:
  data=controller_art.picture_font(data)
 if args.ui_font and f.name=='mj2d00_MessageFont_32_I4.brfnt':
  from message_font import replace_han
  data=replace_han(data,args.ui_font)
 write(f.relative_to(cn),data)
# Reuse the US archive name table; transplant matching CN members by type and name.
def members(b):
 n=struct.unpack_from('>I',b,40)[0]
 for i in range(n):
  at=32+i*12
  name,off,size=struct.unpack_from('>III',b,at)
  if name>>24:continue
  s=32+n*12+name
  yield b[s:b.index(0,s)],at,b[off:off+size]
for f in (us/'Layout').rglob('*.arc'):
 rel=f.relative_to(us)
 data=f.read_bytes()
 parts={name.replace(b'_CN_',b'_EngUS_').replace(b'strap_EngUS_00',b'wiiStrap_EngUS').replace(b'_T.tpl',b'_U.tpl'):chunk for name,at,chunk in members((cn/rel).read_bytes())}
 buf=bytearray(data[:struct.unpack_from('>I',data,12)[0]])
 for name,at,chunk in members(data):
  v=parts.pop(name).replace(b'_T.tpl',b'_U.tpl')
  buf+=bytes(-len(buf)%32)
  struct.pack_into('>II',buf,at+4,len(buf),len(v))
  buf+=v
 assert not parts
 assert [n for n,_,_ in members(bytes(buf))]==[n for n,_,_ in members(data)]
 write(rel,buf)
print('IDs',len(out),'data',len(blob),'capacity',end-start)
Path('messages.json').write_text(json.dumps({hex(k):plain(v) for k,v in out.items()},ensure_ascii=False,indent=1),encoding='utf8')


z=Path('import.zip')
with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
 if args.dual:
  if args.ui_font:
   from message_font import menu_glyphs
   # GameSaveKey includes every path and size under game/. Keep the
   # optional lower-screen atlas beside game/ so existing saves stay active.
   with Path('ui.ddsfont').open('xb') as atlas:
    atlas.write(menu_glyphs(args.ui_font))
  logo=cn.parent/'Layout/logoScreen/logoScreen.arc'
  if logo.is_file():
   from boot_coin import coin_wav
   archive.write(logo,'files/Layout/logoScreen/logoScreen.arc')
   archive.writestr('files/Layout/logoScreen/coin.wav',coin_wav(e1/'files/Sound/wii_mj2d_sound.brsar'))
 for base in ['sys','files']:
  for f in sorted((e1/base).rglob('*')):
   if not f.is_file():continue
   rel=f.relative_to(e1)
   if args.dual and rel.as_posix() in controller_art.PATHS:
    archive.writestr(rel.as_posix(),controller_art.patch(f.stem,f.read_bytes()))
    continue
   if args.dual and rel.as_posix()=='files/Stage/01-41.arc':
    from handheld_ui import castle_exit
    archive.writestr(rel.as_posix(),castle_exit(f.read_bytes()))
    continue
   if args.dual and rel.as_posix() in ('files/US/Layout/openingTitle/openingTitle.arc','files/Layout/fileSelectBase/fileSelectBase.arc',
                                      'files/Layout/corseSelectUIGuide/corseSelectUIGuide.arc'):
    from handheld_ui import dual_menu
    archive.writestr(rel.as_posix(),dual_menu(f.stem,f.read_bytes()))
    continue
   if args.handheld and rel.as_posix()=='files/Layout/gameScene/gameScene.arc':
    from handheld_hud import handheld_hud
    archive.writestr(rel.as_posix(),handheld_hud(f.read_bytes(),dual=args.dual))
    continue
   if args.handheld:
    from handheld_ui import PATHS, enlarge_layout
    if rel.as_posix() in PATHS:
     archive.writestr(rel.as_posix(),enlarge_layout(PATHS[rel.as_posix()],f.read_bytes(),dual=args.dual))
     continue
   replacement=Path('overlay')/rel
   archive.write(replacement if replacement.is_file() and dest in replacement.parents else f,rel.as_posix())
with zipfile.ZipFile(z) as archive:
 assert archive.testzip() is None
 assert len(archive.namelist())==len(set(map(str.lower,archive.namelist())))
 for f in [(e1/'sys/main.dol'),*(e1/'files/rels').glob('*.LZ')]:
  assert archive.read(f.relative_to(e1).as_posix())==f.read_bytes()
 print('verified',len(archive.namelist()),'files',z.stat().st_size)
 print(hashlib.file_digest(z.open('rb'),'sha256').hexdigest())
