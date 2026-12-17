import numpy as np,sys
s=np.unique(np.array([list(map(int,x.split())) for x in open(sys.argv[1]+'.loadsf') if len(x.split())==3]),axis=0)
s=s[(s.min(1)>0)&(s.max(1)<2**62)]/1e6
t=(s[:,1]-s[0,1])/1000
for i in range(int(t.max())+1):
 a=s[(t>=i)&(t<i+1)]
 if len(a)>0:print(i,len(a),round(np.median(a[:,1]-a[:,2]),1),sum(a[:,1]-a[:,2]>36),sum(np.diff(a[:,1])>24))
