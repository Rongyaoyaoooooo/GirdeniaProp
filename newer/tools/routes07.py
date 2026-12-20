from pathlib import Path
from lh import decode
import struct, json
p=Path('source/files')
out=Path('work/lower');out.mkdir(exist_ok=True)
b=(p/'NewerRes/LevelInfo.bin').read_bytes()
def u(off):return struct.unpack_from('>I',b,off)[0]
levels={}
names=Path('tools/levels.zh').read_text().splitlines()
for j,line in enumerate(names):
 if not j:continue
 for i,name in enumerate(line.split('|')):
  if not i:continue
  q=u(8+4*j)+4+i*12
  w,k=b[q]+1,b[q+1]+1
  levels[w,k]=(j*256+i,name,b[q+3])
routes=[]
for line in (p/'Maps/List.txt').read_text().splitlines():
 file=p/(line.strip('/')+'.LH')
 if not file.is_file():continue
 b=decode(file.read_bytes())
 for x in range(u(8)):
  l=u(u(12)+4*x)
  if u(l)!=2:continue
  ns=[u(u(l+12)+4*i) for i in range(u(l+8))]
  pts={a:struct.unpack_from('>hh',b,a) for a in ns}
  edges=[struct.unpack_from('>II',b,u(u(l+20)+4*i)) for i in range(u(l+16))]
  for j in range(1,len(names)):
   nodes={a:levels[tuple(b[a+40:a+42])] for a in ns if u(a+28)==2 and tuple(b[a+40:a+42]) in levels and levels[tuple(b[a+40:a+42])][0]//256==j}
   if not nodes:continue
   # Retain waypoints between stage nodes, cutting off unrelated worlds.
   keep=set(nodes)
   for a in nodes:
    todo=[(a,[])];seen={a}
    for v,path in todo:
     for v1,v2 in edges:
      if v not in (v1,v2):continue
      other=v2 if v1==v else v1
      if other in seen or other not in pts:continue
      seen.add(other)
      if other in nodes:keep.update(path)
      elif u(other+28)!=2:todo.append((other,path+[other]))
   if len(nodes)<2:continue
   # Include entry stubs so the marker can reach signs before the first level.
   for v1,v2 in edges:
    if v1 in keep and v2 in pts and u(v2+28)!=2:keep.add(v2)
    elif v2 in keep and v1 in pts and u(v1+28)!=2:keep.add(v1)
   xx,yy=zip(*(pts[a] for a in keep))
   pos={a:(round(74+812*(pts[a][0]-min(xx))/max(1,max(xx)-min(xx))),round(203+315*(pts[a][1]-min(yy))/max(1,max(yy)-min(yy)))) for a in keep}
   routes.append([j,len(nodes),[[*pos[a],*pos[b2]] for a,b2 in edges if a in keep and b2 in keep],[[*pos[a],*item,*pts[a]] for a,item in nodes.items()],[min(xx),min(yy),max(xx),max(yy)]])
print('routes',[(a,b) for a,b,*_ in routes],flush=True)
(out/'live.json').write_text(json.dumps([names,sorted(routes,key=lambda r:-r[1])],ensure_ascii=False),encoding='utf8')
