def decode(data):
 size=int.from_bytes(data[1:4],'little')
 off=32
 def take(n):
  nonlocal off
  i,j=divmod(off,8);off+=n
  return int.from_bytes(data[i:i+3].ljust(3,bytes(1)),'big')>>(24-j-n)&((1<<n)-1)
 def tree(n,k):
  nonlocal off
  end=off+32*(int.from_bytes(data[off//8:off//8+k],'little')+1)
  off+=k*8
  t=[None]+[take(n) for i in range((end-off)//n)]
  off=end
  return t
 a=tree(9,2);b=tree(5,1)
 def sym(t,n):
  i=1
  while True:
   v=t[i];d=take(1)
   i=(i&~1)+((v&((1<<(n-2))-1))+1)*2+d
   if v&(1<<(n-1-d)):return t[i]
 result=bytearray()
 while len(result)<size:
  v=sym(a,9)
  if v<256:result.append(v)
  else:
   k=sym(b,5);d=1+(k if k<2 else (1<<(k-1))+take(k-1))
   for j in range(v-253):result.append(result[-d])
 return bytes(result)
if __name__=='__main__':
 import re
 from pathlib import Path
 for p in Path('source/files/Layout').glob('*.LH'):
  b=decode(p.read_bytes());assert b[:4]==bytes.fromhex('55aa382d')
  Path('work',p.stem).write_bytes(b)
  print(p.stem,[s.decode('utf-16be') for s in re.findall(rb'(?:\x00[ -~]){3,}',b)][:32],set(re.findall(rb'[\w_]+\.brfnt',b)))
