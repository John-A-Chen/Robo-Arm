from motion import *
def outline(group):
 return np.vstack([pts(p[3],p[2])[:,[0,2]] for p in group.values() if p[3] is not None])
def scan():
 pts1=np.mgrid[-12:48:.5,-96:-30:.5].reshape(2,-1).T
 P=cKDTree(outline({'p':part('palm',T())})).query(pts1)[0]
 I=cKDTree(outline(make(0))).query(pts1)[0]
 for D in [(-22,32,0),(-22,40,8),(-28,40,8),(-28,49,16),(-34,49,16),(-22,49,16),(-28,49,12),(-22,49,20)]:
  t=thumb(0,90,D); th=cKDTree(outline(t)).query(pts1)[0];p=t['Pad'][0].getTranslation();F=np.linalg.norm(pts1-p[[0,2]],axis=1)-8.6
  gap=np.min([P,I,th,F],axis=0)
  k=gap.argmax(); print(D,pts1[k],round(gap[k]*2,2),[round(float(a[k]),1) for a in (P,I,th,F)])
if __name__=='__main__':scan()
