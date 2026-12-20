from lh import decode
from pathlib import Path
import struct
def encode(buf, short=False):
 # LH length alphabet: 0..254 literal bytes, 255 opens a second
 # seven-bit subtree containing 255 and matches of 3..129 bytes.
 def table(n,values,nb):
  bits=''.join(format(v,'0%db'%n) for v in values)
  bits+='0'*(-(8*nb+len(bits))%32)
  body=int(bits,2).to_bytes(len(bits)//8,'big')
  return ((len(body)+nb)//4-1).to_bytes(nb,'little')+body
 def tree(n,depth):
  leaves=1<<depth
  return [(i-i//2-1)|((3<<(n-2)) if i>=leaves//2 else 0) for i in range(1,leaves)]+list(range(leaves))
 t=tree(9,8)
 t[254]&=~128
 t[-1]=0
 t+=tree(9,7)[1:127]+list(range(255,383))
 assert len(t)==765
 out=bytearray([64])+len(buf).to_bytes(3,'little')+table(9,t,2)+table(5,tree(5,4),1)
 bits=cnt=0
 def emit(k,n):
  nonlocal bits,cnt
  bits=(bits<<n)|k;cnt+=n
  while cnt>=8:
   cnt-=8;out.append((bits>>cnt)&255)
  bits&=(1<<cnt)-1
 seen={};i=0
 while i<len(buf):
  j=seen.get(buf[i:i+3],-40000);length=0
  if i-j<=32768:
   while length<129 and i+length<len(buf) and buf[i+length]==buf[j+length]:length+=1
  if length>=4 or (short and length==3 and i-j<=16):
   emit(255,8);emit(length-2,7)
   dist=i-j-1;k=dist.bit_length()
   emit(k,4)
   if k>1:emit(dist^(1<<(k-1)),k-1)
  else:
   length=1;emit(buf[i],8)
   if buf[i]==255:emit(0,7)
  for p in range(i,i+length):seen[buf[p:p+3]]=p
  i+=length
 if cnt:emit(0,8-cnt)
 out+=bytes(-len(out)%4)
 assert decode(out)==buf
 return out
tr={'Tilt':'倾斜','Precise Tilt':'微调角度','Jump':'跳跃','Shake':'摇动','Run':'加速',
'Controls changed to Classic Controller.    Please press   .\n':'已切换为经典控制器操作。\n',
'STAR COINS':'星星币','Total Coins:':'星星币总数','Back #':'返回 #','# Purchase':'# 购买',
'Star Coins:':'星星币','collected':'已收集','unspent':'剩余','Select World     ':'选择世界     ','Earned Here:':'本世界获得'}
def patch():
 texts=''
 for n in ['classic','coin','shop','StarCoins']:
  path=Path('files/Layout',n+'.arc.LH')
  dest=Path('work/zh',path)
  original=decode((Path('source')/path).read_bytes())
  b=bytearray(original)
  changes=[]
  count=struct.unpack_from('>I',b,40)[0]
  for idx in range(1,count):
   tag,pos,size=struct.unpack_from('>III',b,32+12*idx)
   if tag>>24 or b[pos:pos+4]!=b'RLYT':continue
   p=pos+16
   while p<pos+size:
    kind,sz=struct.unpack_from('>4sI',b,p)
    assert 8<=sz<=pos+size-p
    if kind==b'txt1':
     off=struct.unpack_from('>I',b,p+88)[0]
     if off:
      old=b[p+off:p+sz].decode('utf-16be').split(chr(0))[0]
      if old in tr:
       z=tr[old];texts+=z
       data=z.encode('utf-16be')+bytes(2)
       assert len(data)<=sz-off
       b[p+off:p+sz]=data.ljust(sz-off,b'\0')
       struct.pack_into('>H',b,p+78,len(data))
       changes.append(old)
    p+=sz
  assert changes,n
  dest.parent.mkdir(parents=True,exist_ok=True)
  encoded=encode(bytes(b))
  dest.write_bytes(encoded)
  print(n,len(original),len(encoded),changes)
 return texts
if __name__=='__main__':patch()
