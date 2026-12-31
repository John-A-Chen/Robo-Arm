"""Shared numbers and kinematics for Hand-V4-final. mm; x to fingertips, y to thumb side, z back of hand; middle knuckle at 0."""
import sys,math,numpy as np
V4="C:/Users/John/Documents/GitHub/Robo-Arm/design/Hand-V4/"
sys.path.insert(0,V4+"inputs"); import kin
PIVOT=(-81.,36.,-6.); JX,RAD,PITCH=36.,40.,40.; XH=-97.          # thumb first joint from the roll pivot, its lean, and the servo horn face
FY=dict(index=21.5,middle=0.,ring=-21.5,little=-43.)
# proximal, middle bone, end (mm)
LEN=dict(index=(37.583,22.14,20.2),middle=(37.583,26.1,25.2),ring=(37.583,22.14,20.2),little=(30.1,18.15,20.0),thumb=(26.0,None,27.0))
P0=37.583; A=np.array([-2.45,-7.3]); C0=np.array([35.792,-6.248]); ROD=np.array([-5.06,10.37])
def T(x=0,y=0,z=0):
    a=np.eye(4); a[:3,3]=x,y,z; return a
def R(d,axis=2):
    a=T(); b=math.radians(d); c,s=math.cos(b),math.sin(b); i,j=(axis+1)%3,(axis+2)%3; a[i,i]=a[j,j]=c; a[i,j]=-s; a[j,i]=s; return a
def setk(L1,L2,LP,LD):
    kin.T=np.array([-50.04,9.]); kin.CLOSED=45.; kin.P0=np.array([L1,0.]); kin.Q0=np.array([L2,-.398])
    kin.C0=C0+[L1-P0,0]; kin.LP=LP; kin.LD=LD
def solve(degs,f,links):
    L1,L2,_=LEN[f]; setk(L1,L2 or 22.14,links[f][0],links[f][1] or 19.2); return kin.solve(degs)
def curl(c,f,links): return solve(np.linspace(0,c,max(2,int(c*2)+1)),f,links)[-1]
def thumb_frame(roll): return T(*PIVOT)@R(-roll,0)@T(JX,RAD)@R(PITCH)
def finger_frame(f): return T(0,FY[f])@R(90,0)
