"""No-gear-phase opposed turntable: genuine lever and links, explicit fit stops."""
from __future__ import annotations
import argparse, hashlib, json, math, os, sys
from zipfile import ZipFile
from functools import lru_cache
from itertools import combinations,product
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation

P=Path(__file__).resolve().parent
DEFAULT=P/'frozen/mechanical/experiments/three-way/stock-technic/turntable/correction'
FOUR=Path(os.environ.get("QC_TURNTABLE_NATIVE",DEFAULT)).resolve()
sys.path.insert(0,str(FOUR))
import build_integrated_turntable_candidate as F
from native_check import bounds, gap, crossing
B=F.b
X,Y,Z=np.eye(3)
PIN_Y=np.column_stack((Y,-X,Z))
PIN_NEG_Y=np.column_stack((-Y,X,Z))
BUSH_Y=np.column_stack((X,-Z,Y))
RING_Z_BACK=np.column_stack((-Z,Y,X))
CV=np.diag([1.,-1.,-1.])
R=8.
LINK=32.
AY=48.

def zdatum(mode):return (-48.,4.) if mode.startswith('v1') or mode=='v2' else (-44.,0.)

def jaw(angle,mode='v3'):
    zz,d=zdatum(mode)
    a=math.radians(angle)
    return R*math.cos(a)+math.sqrt(LINK**2-(d-R*math.sin(a))**2)-27.
def angle(q,mode='v3'):
    q=float(q)
    if not 0.<=q<=12.:raise ValueError('Guard travel at the native jaw stops')
    return brentq(lambda a:jaw(a,mode)-q,14.,179.)

def phase(q,mode='v3'):
    a=math.radians(angle(q,mode))
    v=math.cos(a)*X+math.sin(a)*Z
    return np.column_stack((v,Y,np.cross(v,Y)))

def kin(q,mode='v3'):
    z0,d=zdatum(mode)
    a=math.radians(angle(q,mode))
    return [(np.array([s*R*math.cos(a),y,z0+s*R*math.sin(a)]),
             np.array([s*(27.+q),56.,z0+s*d]),s) for s,y in ((1.,62.),(-1.,66.))]

def axes(d):
    u=np.array(d,dtype=float);u/=np.linalg.norm(u)
    return np.column_stack((np.cross(Y,u),Y,u))

def model(q,mode='v3'):
    z0,_=zdatum(mode)
    shaft_phase=phase(q,mode)
    x=[]
    def stock(id,n,pos,A,col=72):
        x.append(dict(id=id,part=str(n)+'.dat',xyz_mm=np.array(pos),rot=np.array(A),color=col))
    for p,j,s in kin(q,mode):
        hand='R' if s>0 else 'L'
        dp=p-np.array([0.,p[1],z0]);dj=j-p;dj[1]=0.
        c=(p+j)/2.;c[1]=56.
        stock('crank-'+hand,41677,[0.,p[1],z0],axes(dp),14)
        stock('rod-'+hand,32316,c,axes(dj),4 if s>0 else 2)
        stock('crank-pin-'+hand,4519,[p[0],(p[1]+56.)/2.,p[2]],PIN_Y,0)
        stock('jaw-pin-'+hand,3673,[j[0],52.,j[2]],PIN_Y,0)
        if s<0:stock('upper-crank-stick-spacing','32123a',[p[0],62.,p[2]],axes(X) if mode.startswith('v1') else BUSH_Y,71)
    if mode.startswith('mount'):
        if mode in ('mount-head','mount-head-top','mount-crosshead'):
            pin={'mount-head':15462,'mount-head-top':87083,'mount-crosshead':5713}[mode]
            with ZipFile(P/'ldraw'/f'{pin}.zip') as f:
                for name in f.namelist():
                    leaf=name.partition('/')[2]
                    if name.endswith('.dat') and leaf not in B.ac.RAW:
                        B.ac.RAW[leaf]=f.read(name).decode('utf-8-sig').splitlines()
            stock('mounted-full-crank-axle',pin,[0.,{15462:79.2,87083:76.,5713:88.}[pin],z0],shaft_phase@(PIN_NEG_Y if pin in (15462,5713) else PIN_Y),0)
        else:
            stock('mounted-full-crank-axle',3705,[0.,76.,z0],shaft_phase@PIN_Y,0)
        stock('mounted-front-thrust-gap',3713,[0.,72.,z0],BUSH_Y,71)
        if mode!='mount-crosshead':
            stock('mounted-axial-catch-upper','32123a',[0.,86.,z0],BUSH_Y,4)
        else:
            a=math.radians(angle(q,mode))
            v=math.cos(a)*X+math.sin(a)*Z
            stock('crosshead-captured-pin',3673,[0.,88.,z0],np.column_stack((v,Y,np.cross(v,Y))),0)
            stock('crosshead-cap-over-station',32316,[0.,96.,z0],axes(X),72)
            for w,tag in ((-16.,'L'),(16.,'R')):
                stock('crosshead-cap-thickness-'+tag,32523,[w,88.,z0],axes(Z),72)
                stock('crosshead-cap-through-pin-'+tag,6558,[w,88.,z0],PIN_Y,0)
        stock('mounted-7L-real-bearing-beam',32524,[0.,80.,z0],axes(X),72)
        for w,tag in ((-24.,'L'),(24.,'R')):
            stock('mounted-rear-index-15100-'+tag,15100,[w,64.,-52.],RING_Z_BACK,0)
            stock('mounted-stock-return-3L-'+tag,32523,[w,72.,-44.],axes(Z),72)
            stock('mounted-return-rear-pin-'+tag,3673,[w,68.,-52.],PIN_Y,0)
            stock('mounted-bearing-outboard-pin-'+tag,3673,[w,76.,-44.],PIN_Y,0)
    else:
        stock('common-keyed-crank-axle',3705 if mode.startswith('v1') else 4519,[0.,64. if mode.startswith('v1') else 72.,z0],shaft_phase@PIN_Y,0)
    return x

@lru_cache(None)
def assembly():return F.lay()[0]

RACK_MOTION={'jaw-rack-left','jaw-rack-right','jaw-12t','positive-floating-pull-left','positive-floating-pull-right'}
RACK_SUPPORT=('OEM-','pinion-front-','pinion-rear-','fixed-datum-')
OUTWARD={'upper-outward-datum','lower-outward-datum'}
def dropped(k,mode):
    return k in RACK_MOTION or (mode!='v1' and k.startswith(RACK_SUPPORT)) or (not mode.startswith('v1') and k in OUTWARD)

@lru_cache(None)
def left_right(q,mode):
    own=assembly();p={'jaw_left':q,'jaw_right':q,'jaw_gear':0.}
    B.ac.N=own
    m,o=B.ac.transform(own['coupler'],{},p)
    return [(k,v['meshId'],(B.mv(v,own,p)-o)@m) for k,v in own.items() if v.get('meshId') and not dropped(k,mode)]

@lru_cache(None)
def native(n):return B.ac.tris(n)*.4

def mesh(p):return native(p['part'])@p['rot'].T+p['xyz_mm']

def intended(a,b,mode):
    drivers={'common-keyed-crank-axle','mounted-full-crank-axle'}
    for side,fixture in [('R','rack-yoke--44'),('L','left:rack-yoke--52' if zdatum(mode)[1] else 'left:rack-yoke--44')]:
        pair=[{'crank-'+side,'crank-pin-'+side},{'rod-'+side,'crank-pin-'+side},
              {'rod-'+side,'jaw-pin-'+side},{fixture,'jaw-pin-'+side}]
        if side=='L':pair += [{'upper-crank-stick-spacing','crank-pin-L'}]
        pair += [{'crank-'+side,k} for k in drivers]
        if {a,b} in pair:return True
    for k,j in ((a,b),(b,a)):
        if k=='crosshead-captured-pin' and j=='mounted-full-crank-axle':return True
        for h in ('R','L'):
            if k=='crosshead-cap-through-pin-'+h and j in ('crosshead-cap-over-station','crosshead-cap-thickness-'+h,'mounted-7L-real-bearing-beam'):return True
        if k=='mounted-full-crank-axle' and j in ('mounted-front-thrust-gap','mounted-axial-catch-upper','mounted-7L-real-bearing-beam'):return True
        for hand,w in [('L','-24'),('R','24')]:
            if k=='mounted-rear-index-15100-'+hand and j=='fixed-3191-L-'+w:return True
            if k=='mounted-return-rear-pin-'+hand and j in ('mounted-stock-return-3L-'+hand,'mounted-rear-index-15100-'+hand):return True
            if k=='mounted-bearing-outboard-pin-'+hand and j in ('mounted-stock-return-3L-'+hand,'mounted-7L-real-bearing-beam'):return True
    return False

def audit(q,mode):
    p=[(a['id'],a['part'],mesh(a)) for a in model(q,mode)]
    bad=[];fit=[]
    for a,b in list(product(p,left_right(q,mode)))+list(combinations(p,2)):
        if gap(a[2],b[2])>=-1e-7:continue
        v=crossing(a[2],b[2])
        if v is not None:
            (fit if intended(a[0],b[0],mode) else bad).append(dict(ids=[a[0],b[0]],parts=[a[1],b[1]],witness_coupler_mm=v))
    return dict(jaw_mm=q,math_crank_angle_deg=angle(q,mode),strict_nonmating=bad,known_joint_contacts=fit)

def export(q,mode,path):
    base=assembly()
    nodes={p:base[p] for p in ('frame','center-y','center-z','coupler')}
    for p in ('rack-yoke--44','left:rack-yoke--52' if zdatum(mode)[1] else 'left:rack-yoke--44'):
        n=base[p].copy();n['parent']='coupler'
        n['position']=[n['position'][0]+q*(-1 if p.startswith('left:') else 1),*n['position'][1:]]
        nodes[p]=n
    for k in model(q,mode):
        qs=Rotation.from_matrix(k['rot']@CV).as_quat().tolist()
        nodes[k['id']]=dict(id=k['id'],partId=k['part'].removesuffix('.dat'),meshId=k['part'],position=k['xyz_mm'].tolist(),
             quaternion=qs,parent='coupler',color=k['color'],includeInBom=True)
    B.b.write_mpd(list(nodes.values()), B.b.joints(), B.ac.RAW, path, {})

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mode',choices=['v1','v2','v3','mount','mount-head','mount-head-top','mount-crosshead'],default='v3')
    cfg=ap.parse_args();mode=cfg.mode
    out=[]
    for q in (0.,0.5,1.,2.,4.,6.,8.,10.,11.,11.5,12.):
        a=audit(q,mode)
        print(mode,q,len(a['strict_nonmating']),a['strict_nonmating'][:1],flush=True)
        out.append(a)
    result=dict(status='HOLD_ACTUAL_AXIS_CAPTURE_SERVO_LOAD_AND_MOVING_COUPLER',mode=mode,
          scope='Native HOME local coupler geometry, not a fourbar moving or loaded acceptance. Two independent support rods and stops, jaw blocks and two existing motor cases not deleted.',
          source=hashlib.sha256((FOUR/'build_integrated_turntable_candidate.py').read_bytes()).hexdigest(),
          excluded_rack_components=[k for k in assembly() if dropped(k,mode)],angles_deg=[angle(12.,mode),angle(0.,mode)],results=out)
    (P/f'turntable-rocker-{mode}-envelope.json').write_text(json.dumps(result,indent=2)+'\n')
    for q,lab in [(0.,'closed'),(6.,'middle'),(12.,'open')]:export(q,mode,P/f'rocker-{mode}-{lab}.mpd')

if __name__=='__main__':main()
