"""Where every part sits for given joint angles."""
import sys,json,math,numpy as np; sys.path.insert(0,"v4g"); from common import *
L=json.load(open("v4g/links.json")); deg=math.degrees
R_="C:/Users/John/Documents/GitHub/Robo-Arm/cad/"
def actuator(G,s):
    A_=G@T(-50.04,9)@R(deg(s["act"]))@R(180,0)
    return [("Housing",A_),("Lid",A_),("Eye",A_@T(s["stroke"]))]
def finger(f,c):
    G=finger_frame(f); s=curl(c,f,L); at=lambda a,p=(0,0):G@T(*p)@R(deg(s[a]))
    little=f=="little"; mid=f=="middle"
    d=[("LittlePlateL" if little else "PlateL",at("a1")),("LittlePlateR" if little else "PlateR",at("a1")),("LittleSpacer" if little else "Spacer",at("a1")),
       (f.title()+"MidL" if little or mid else "MidL",at("a2",s["P"])),(f.title()+"MidR" if little or mid else "MidR",at("a2",s["P"])),
       ("MiddleTip" if mid else "IndexTip" if f=="index" else "Tip",at("a3",s["Q"])),
       ("LittleLinkPIP" if little else "LinkPIP",at("lp",kin.A)),((f.title()+"LinkDIP") if little or mid else "LinkDIP",at("ld",s["C"]))]
    return d+actuator(G,s)
def thumb(c,roll):
    G=thumb_frame(roll); s=curl(c,"thumb",L); at=lambda a,p=(0,0):G@T(*p)@R(deg(s[a]))
    d=[("ThumbBase",T(*PIVOT)@R(-roll,0)),("ThumbPlateL",at("a1")),("ThumbPlateR",at("a1")),("ThumbSpacer",at("a1")),("ThumbTip",at("a2",s["P"])),("ThumbLink",at("lp",kin.A))]
    return d+actuator(G,s)
# motor end and plug of each actuator, as boxes in the actuator's own frame
BOXES={"MotorEnd":(-3.8,5.1,-6.5,6,17.8,13),"Plug":(-9,17.7,-6.5,10.3,5.6,13)}
