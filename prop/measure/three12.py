import cv2, numpy as np,struct,sys
tag=sys.argv[1]
d=open(tag+'.mp4','rb').read(); off=d.index(b'#VV1NSC0PET1ME2#')
t=np.frombuffer(d,'<i8',struct.unpack_from('<I',d,off+28)[0],off+32)/1e6
e=np.loadtxt(tag+'.events',usecols=2,ndmin=1)[::2]/1e6
v=cv2.VideoCapture(tag+'.mp4')
f=np.stack([v.read()[1][404:634,323:376].copy() for i in t])
b,g,r=f.astype('int16').transpose(3,0,1,2)
hat=((r>140)&(r>g*2)&(r>b*2)).sum(2)
top=120+np.argmax(hat[:,120:]>=6,axis=1)
feet=(f[:,216:228,7:45].max(3)<95).sum((1,2))
for a in e[:4]:
 k=t.searchsorted(a)
 print(np.round(t[k:k+6]-a,1),feet[k-2:k+6],top[k-2:k+6])
sf=np.unique(np.array([list(map(int,x.split())) for x in open(tag+'.sf') if len(x.split())==3]),axis=0)
u=np.loadtxt(tag+'.events',usecols=3,ndmin=1)[::2]/1e6
sf=sf[(sf.min(axis=1)>0)&(sf.max(axis=1)<2**62)]/1e6+np.median(e-u)
rows=[]
for i,a in enumerate(e):
 k=t.searchsorted(a)
 assert feet[k-1]>110 and abs(top[k-1]-146)<5,(i,feet[k-1],top[k-1])
 j=k+np.where(feet[k:k+12]<80)[0][0]
 h=k+np.where(top[k:k+12]<top[k-1]-4)[0][0]
 rows.append([i,i%3,t[j]-a,t[h]-a,t[j]-t[j-1],a-sf[sf[:,1].searchsorted(a)-1,1]])
r=np.array(rows)
np.savetxt(tag+'.csv',r,delimiter=',',header='i,group,feet,hat,gap,phase',fmt='%.3f')

for j in range(3):
 a=r[j::3]
 print(j,len(a),'foot',np.round(a[:,2],1),'hat',np.round(a[:,3],1),'med p90',np.round(np.percentile(a[:,2:4],[50,90],axis=0),2))
print('sf',np.percentile(sf[:,1]-sf[:,2],[10,50,90]),sum(np.diff(sf[:,1])>24))

d=np.abs(np.diff(f[:,140:225,6:46].astype('int16'),axis=0)).mean((1,2,3))
for th in [8,15,20]:
 for a in (e[::3],e[1::3],e[2::3]):
  l=[t[np.where((t[1:]>=b)&(t[1:]<b+200)&(d>th))[0][0]+1]-b for b in a]
  print(th,np.round(np.percentile(l,[50,90]),2),np.round(l,1))
k=t.searchsorted(e[1]);cv2.imwrite(tag+'spin.jpg',np.hstack([x[126:] for x in f[k-1:k+8]]))
