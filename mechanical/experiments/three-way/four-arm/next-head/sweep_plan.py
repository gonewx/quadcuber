"""Named legal geometry stages for original and bridge-head simulations.

Axes are native LDraw (+Y down). Roll is the existing head-native shaft angle;
cube turn angles are mathematical world-axis values, not motor commands.
No new linear hand axis, overlapping perpendicular rotations, or loaded cube
motion in an unverified clamp is implied by the geometry.
"""
from dataclasses import dataclass,field,replace
import math
import numpy as np

ARMS="RLFB"
FACES={"R":(0,1),"L":(0,-1),"F":(2,1),"B":(2,-1)}
CUBE=56.0
PITCH=CUBE/3
TRAY=40.8
BASE=np.zeros(3)


def rotation(axis,deg):
    c,s=np.cos(np.radians(deg)),np.sin(np.radians(deg))
    if axis==0:return np.array([[1,0,0],[0,c,-s],[0,s,c]])
    if axis==1:return np.array([[c,0,s],[0,1,0],[-s,0,c]])
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])


def arm_matrix(arm):
    return rotation(1,{"L":0.,"R":180.,"F":90.,"B":-90.}[arm])


@dataclass
class Pose:
    strokes:dict
    rolls:dict
    tray:float=0.
    cube_pos:np.ndarray=field(default_factory=lambda:np.zeros(3))
    spins:dict=field(default_factory=dict)     # (world axis, slab sign): degrees
    whole:tuple|None=None                     # world axis, degrees
    support:str=""


@dataclass
class Phase:
    name:str
    start:Pose
    end:Pose
    kind:str

    def at(self,t):
        li=lambda a,b:a+(b-a)*t
        return Pose({a:li(self.start.strokes[a],self.end.strokes[a]) for a in ARMS},
                    {a:li(self.start.rolls[a],self.end.rolls[a]) for a in ARMS},
                    li(self.start.tray,self.end.tray),li(self.start.cube_pos,self.end.cube_pos),
                    {k:li(self.start.spins.get(k,0.),self.end.spins.get(k,0.))
                     for k in self.start.spins.keys()|self.end.spins.keys()},
                    None if not(self.start.whole or self.end.whole) else (
                        (self.start.whole or self.end.whole)[0],
                        li(self.start.whole[1] if self.start.whole else 0.,self.end.whole[1] if self.end.whole else 0.)),
                    self.start.support+" → "+self.end.support)

    def times(self, degrees=5., mm=2.):
        changed_angles=[abs(self.end.rolls[a]-self.start.rolls[a]) for a in ARMS]
        changed_angles.extend(abs(self.end.spins.get(k,0.)-self.start.spins.get(k,0.))
                              for k in self.start.spins.keys()|self.end.spins.keys())
        if self.end.whole:
            changed_angles.append(abs(self.end.whole[1]-(self.start.whole[1] if self.start.whole else 0.)))
        distances=[abs(self.end.strokes[a]-self.start.strokes[a]) for a in ARMS]
        distances.extend((abs(self.end.tray-self.start.tray),np.linalg.norm(self.end.cube_pos-self.start.cube_pos)))
        n=max(1, math.ceil(max(changed_angles)/degrees),math.ceil(max(distances)/mm))
        pts=set(np.linspace(0,1,n+1))
        for ang in changed_angles:
            if ang>=45.:
                pts.update(a/ang for a in range(45,int(ang)+1,45))
        return sorted(map(float,pts))


def pose(strokes=0.,rolls=0.,tray=TRAY,cube_y=0.,support="",spins=None,whole=None):
    values=lambda x:{a:(x.get(a,0.) if isinstance(x,dict) else float(x)) for a in ARMS}
    return Pose(values(strokes),values(rolls),tray,np.array([0.,cube_y,0.]),spins or {},whole,support)


def phases(open_mm):
    all_upper=pose(open_mm,50,0,cube_y=-68,support="独立装入")
    seated=replace(all_upper,cube_pos=BASE,support="托盘")
    fb_zero=replace(seated,rolls={"R":50.,"L":50.,"F":0.,"B":0.})
    fb_held=replace(fb_zero,strokes={"R":open_mm,"L":open_mm,"F":0.,"B":0.},support="托盘＋F/B")
    below=replace(fb_held,tray=TRAY,support="F/B")
    lr_horiz=replace(below,rolls={"R":90.,"L":90.,"F":0.,"B":0.})
    handoff=replace(lr_horiz,strokes={a:0. for a in ARMS},support="两对")
    idle=pose(support="两对竖直")
    resting=replace(below,tray=0.,support="托盘＋F/B")
    yield Phase("load-in",all_upper,seated,"insert")
    yield Phase("approach-FB",seated,fb_zero,"roll")
    yield Phase("grip-FB",fb_zero,fb_held,"jaw")
    yield Phase("tray-drop",fb_held,below,"tray")
    yield Phase("handoff-LR-turn-open",below,lr_horiz,"roll")
    yield Phase("handoff-RL-grip",lr_horiz,handoff,"jaw")
    yield Phase("handoff-FB-release",handoff,replace(handoff,strokes={"R":0.,"L":0.,"F":open_mm,"B":open_mm},support="R/L"),"jaw")
    yield Phase("handoff-RL-release",idle,replace(idle,strokes={"R":open_mm,"L":open_mm,"F":0.,"B":0.},support="F/B"),"jaw")
    yield Phase("handoff-FB-regain",replace(idle,strokes={"R":0.,"L":0.,"F":open_mm,"B":open_mm},support="R/L"),idle,"jaw")
    yield Phase("return-lift",below,resting,"tray")
    yield Phase("return-release",resting,replace(resting,strokes={a:open_mm for a in ARMS},support="托盘"),"jaw")
    yield Phase("return-park",replace(resting,strokes={a:open_mm for a in ARMS}),seated,"roll")
    yield Phase("return-extract",seated,all_upper,"insert")
    for arm in ARMS:
        ax,side=FACES[arm]
        for deg in (-180,-90,90,180):
            end=replace(idle,rolls={**idle.rolls,arm:-deg},spins={(ax,side):side*deg},
                        support=("F/B" if ax==0 else "R/L")+"抗反扭")
            yield Phase(f"turn-{arm}-{deg:+}",idle,end,"one-face")
        free=replace(idle,strokes={**idle.strokes,arm:open_mm},
                     support=("F/B" if ax==0 else "R/L")+"保持")
        for deg in (-90,90,180):
            yield Phase(f"air-{arm}-{deg:+}",free,replace(free,rolls={**free.rolls,arm:float(deg)}),"air")
    for pair,ax in (("RL",0),("FB",2)):
        for signs in ((90,90),(90,-90),(-90,-90),(180,180)):
            roll=idle.rolls|dict(zip(pair,(-x for x in signs)))
            spins={FACES[a]:FACES[a][1]*x for a,x in zip(pair,signs)}
            yield Phase(f"dual-{pair}-{signs[0]:+}-{signs[1]:+}",idle,replace(idle,rolls=roll,spins=spins),"two-face")
        start=pose({a:(0. if a in pair else open_mm) for a in ARMS},support=pair+"承重")
        for deg in (-180,-90,90,180):
            end=replace(start,rolls={a:(-FACES[a][1]*deg if a in pair else 0.) for a in ARMS},whole=(ax,deg))
            yield Phase(f"flip-{'XYZ'[ax]}-{deg:+}",start,end,"whole")


@dataclass
class CubeCell:
    i:tuple
    center:np.ndarray
    rotation:np.ndarray

def cubies(p):
    for x in (-1,0,1):
        for y in (-1,0,1):
            for z in (-1,0,1):
                i=(x,y,z)
                if i==(0,0,0):continue
                ax,deg=p.whole or (0,0.)
                W=rotation(ax,deg)
                for (a,s),q in p.spins.items():
                    if i[a]==s:
                        W=rotation(a,q)@W
                yield CubeCell(i,W@(PITCH*np.array(i))+p.cube_pos,W)


def allowed_rubber(arm,material,cell,p,close_window_mm=1.0):
    if material!="rubber" or p.strokes[arm]>close_window_mm:
        return False
    world=arm_matrix(arm)@rotation(0,p.rolls[arm])
    x,y,z=world.T@(cell.center-p.cube_pos)
    return x<-PITCH/2 and abs(z)<PITCH/2 and abs(y)>PITCH/2
