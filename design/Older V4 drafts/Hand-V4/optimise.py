from motion import *
D=json.load(open('results/geometry.json'))
# Binary search on the advancing finger only in its first closing interval.
def pinch(w,g,j):
 ref=thumb(j,90,D,True)['Pad'][2];p=pts([22,-1,0],ref);r=-p[2]-25
 if r<29:return
 roll=round(float(np.degrees(np.arccos(((21.5 if w=='I' else 0)-18)/r))),1)
 th=thumb(j,roll,D,True)['Pad'];lo,hi=0,410
 if dist(th,digitTip(41,w))>g+.14:
  hits=[i for i in range(5,42,2) if dist(th,digitTip(i,w))<g+.14]
  if not hits:return
  hi=min(hits)*10
 while hi-lo>1:
  m=(lo+hi)//2
  if dist(th,digitTip(m/10,w))<g+.14:hi=m
  else:lo=m
 a=digitTip(lo/10,w);gap,q=dist(th,a,True)
 if not g+.10<gap<g+.65:return
 d=(q[1]-q[0])/gap;dn=-d@th[2][:3,1];df=d@a[2][:3,1];local=pts(q[0],np.linalg.inv(th[2]));f=pts(q[1],np.linalg.inv(a[2]))
 if local[0]<20 or f[0]<8 or min(dn,df)<.1:return
 return [round(float(min(dn,df)),3),roll,lo/10,j,round(gap,3),round(float(dn),2),round(float(df),2),*np.mean(q,0).round(3)]
if __name__=='__main__':
 for w,g in [('I',0),('M',0),('I',10)]:
  cand=sorted([k for j in range(3,32) if (k:=pinch(w,g,j))],reverse=True)
  print(w,g,flush=True)
  for line in cand[:6]: print(*line,flush=True)
  np.savetxt(f'results/{w}{g}.csv',cand,delimiter=',',header='minFacing,roll,finger,thumb,gap,thumbFacing,fingerFacing,x,y,z',fmt='%.4f')
