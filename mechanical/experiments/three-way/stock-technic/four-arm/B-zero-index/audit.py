"""Original 979 B-centre index: true half-turn counterexample and a single passive tag."""
from functools import cache
from hashlib import sha256
from pathlib import Path
from itertools import product
import importlib.util
import sys,json,numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,rel=row.split('  ',1)
    assert sha256((root/rel).read_bytes()).hexdigest()==h,rel
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
base=root/'mechanical/experiments/three-way'
sc=importlib.util.spec_from_file_location('frozen_B',base/'four-arm/build.py')
B=importlib.util.module_from_spec(sc);sc.loader.exec_module(B)
C,M=B.C,B.M
nk=base/'stock-technic/turntable/correction/native_check.py'
kern={};exec(compile(nk.read_text(),'native_check.py','exec'),kern)
box,strict=kern['bounds'],kern['crossing']
prev=json.loads((base/'stock-technic/four-arm/fixed-B-cheek-stop/report.json').read_text())['new']
cage=[(row['id'],row['part'],(C.mesh(row['part'])@np.asarray(row['rotation']).T)*.4+row['xyz']) for row in prev]
seat=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(seat)==311 and len(cage)==14
def original(q,phi,ff=50):
    pp=C.state_parts({a:(q if a=='B' else M.OPEN_S,phi if a=='B' else ff if a=='F' else 50)for a in M.ARMS},True)
    return pp
def b_only(q,phi):return [p for p in original(q,phi) if p.arm=='B']
def vert(g):return frozenset(tuple(x)for x in np.round(g.reshape(-1,3),10))
b0=b_only(0,0);bo=b_only(M.OPEN_S,0);b180=b_only(0,180);bo180=b_only(M.OPEN_S,180)
indices=[i for i,p in enumerate(bo)if p.head]
same=[i for i in indices if np.allclose(b0[i].pos,bo[i].pos)and np.allclose(b0[i].rot,bo[i].rot)]
twin={}
for i in same:
    p=b0[i]
    xs=[j for j in same if p.name==b180[j].name and np.allclose(p.pos,b180[j].pos,atol=1e-7,rtol=0)
        and np.allclose(box(C.world(p)),box(C.world(b180[j])),atol=1e-7,rtol=0)]
    assert xs,i
    twin[str(i)]=xs
assert len(b0)==167 and len(indices)==73 and len(same)==42
assert twin['100']==[109] and twin['114']==[114]
assert vert(C.world(b0[100]))==vert(C.world(b180[109]))
assert vert(C.world(b0[114]))==vert(C.world(b180[114]))
assert all(i not in same for i in (141,150))
origAsym={}
for i in (141,150):
    o,p,h=[x[i] for x in (b0,bo,bo180)]
    origAsym[str(i)]=dict(part=o.name,closed_mm=(o.pos*.4).round(6).tolist(),
                         open_mm=(p.pos*.4).round(6).tolist(),openHalfTurn_mm=(h.pos*.4).round(6).tolist())
shoe={}
for a,i in [(0,100),(-.1,100),(.1,100),(180,109),(179.9,109),(180.1,109)]:
    g=C.world(b_only(M.OPEN_S,a)[i])
    shoe[str(a)]=[dict(shoe=j,point_mm=strict(h,g)) for j,n,h in cage if n=='32523.dat']
assert shoe['0']==shoe['180'] and shoe['-0.1']==shoe['179.9'] and shoe['0.1']==shoe['180.1']
assert all(row['point_mm'] is None for row in shoe['0'])
assert sum(row['point_mm'] is not None for row in shoe['-0.1'])==sum(row['point_mm'] is not None for row in shoe['0.1'])==1
@cache
def corners(n):
    return np.array(list(product(*zip(*box(C.mesh(n))))))
@cache
def obs(q,a,ff):
    indices={};out=[]
    for p in seat+original(q,a,ff):
        k=indices.get(p.arm,0);indices[p.arm]=k+1
        l,r=box((corners(p.name)@p.rot.T+p.pos)*.4)
        out.append((str(p.arm)+str(k),p.name,p,l,r))
    return out
center=np.array([-36.,0.,-64.])
def marker(a):
    rr=M.ARM_ROT['B']@M.rot_x(a)@M.ARM_ROT['B'].T
    return (C.mesh('2780.dat')*.4+center)@rr.T
def clashes(g,o,with_cage,ignore=()):
    lo,hi=box(g)
    out=[(i,n,v) for i,n,p,l,r in o if i not in ignore and np.all(l<=hi+1e-8)
         and np.all(r>=lo-1e-8) and (v:=strict(g,C.world(p))) is not None]
    if with_cage:
        out.extend((i,n,v)for i,n,h in cage if(v:=strict(g,h)) is not None)
    return out
station=[]
m=marker(0)
for ff in (50,0):
    for s in np.linspace(0,M.OPEN_S,9):
        p=b_only(float(s),0)[100]
        assert np.array_equal(p.pos,b0[100].pos) and np.array_equal(p.rot,b0[100].rot)
        station.append((ff,float(s),clashes(m,obs(float(s),0,ff),True,('B100',))))
assert not any(x[-1]for x in station)
expected=clashes(m,obs(M.OPEN_S,0,50),True)
assert len(expected)==1 and expected[0][0:2]==('B100','32524.dat')
path=[(float(d),clashes(m+[-d,0,0],obs(M.OPEN_S,0,50),True,('B100',)))for d in np.linspace(16,0,33)]
sweep=[(p,clashes(marker(p),obs(M.OPEN_S,p,50),False,('B100',)))for p in range(50,-1,-2)]
assert len(path)==33 and len(sweep)==26 and not any(x[1]for x in path+sweep)

# Nominal comparison of two parallel rays in one fixed-frame coordinate system. The
# segment is intentionally finite. No sensor, mounting, certainty or permit inferred.
rays=((-41.2,-.65),(-41.2,1.65))
def depths(t,xy):
    e1=t[:,1,:]-t[:,0,:];e2=t[:,2,:]-t[:,0,:]
    wx=np.array(xy)-t[:,0,:2]
    d=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];q=abs(d)>1e-9
    u=np.divide(wx[:,0]*e2[:,1]-wx[:,1]*e2[:,0],d,out=np.zeros_like(d),where=q)
    v=np.divide(e1[:,0]*wx[:,1]-e1[:,1]*wx[:,0],d,out=np.zeros_like(d),where=q)
    z=t[:,0,2]+u*e1[:,2]+v*e2[:,2]
    q=q&(u>1e-6)&(v>1e-6)&(u+v<1-1e-6)&(z>-77)&(z<-54)
    return sorted(set(float(c)for c in z[q].round(6)))
def look(q,a,ff,tagged):
    out=[]
    for xy in rays:
        traces=[]
        for i,n,p,l,r in obs(q,a,ff):
            if all(l[:2]<=xy)and all(r[:2]>=xy)and l[2]<-54 and r[2]>-77:
                if z:=depths(C.world(p),xy):traces.append((z[0],i,n))
        for i,n,g in cage+[('index-pin','2780.dat',marker(a))]*tagged:
            if z:=depths(g,xy):traces.append((z[0],i,n))
        out.append(min(traces)if traces else None)
    diff=round(out[1][0]-out[0][0],6)if all(out)else None
    return dict(firstDepthZ_mm=out,secondMinusFirst_mm=diff)
view=[]
for s in (0,M.OPEN_S):
    for a in (-5,-2,-.1,0,.1,2,5,50,90,180):
        row=look(s,a,50,True);row.update(phi_deg=a,q_LDU=s);view.append(row)
        if abs(a)<=.1:assert all(x and x[1]=='index-pin'for x in row['firstDepthZ_mm'])
        if a==180:assert row['firstDepthZ_mm']==[None,None]
        if a==50:assert all(x and x[1]=='B164'for x in row['firstDepthZ_mm'])
m0=look(0,0,50,True);m50=look(0,50,50,True)
assert m0['secondMinusFirst_mm']>.5 and m50['secondMinusFirst_mm']<-.15
pin_missing=look(0,0,50,False);assert pin_missing['firstDepthZ_mm']==[None,None]
print(json.dumps(dict(status='HOLD_POSITION_WITNESS_ONLY_NOT_A_LOCK',partsPerOriginalB=167,
    coRotatingOriginalInstances=len(indices),jawIndependentEndpointMatches=twin,
    oldB100B109AndGearRingVertexSetsMatchAt0and180=True,originalPinAsymMovesWithJaw=origAsym,
    oldShoesInheritedHalfTurnAmbiguity=shoe,
    addedPassiveMarker=dict(part='2780.dat',host='B100_32524',centerAt0_mm=center.tolist(),
      axisAt0='+X',newDriveCount=0,expectedNominalBorePinMeshPair=expected,
      simultaneousRLGainedPermission=False,mechanicalCaptivityProven=False),
    highTrayCageStaticBracketOnly=station,addedMarkerAssemblyWithOldCageSamples=path,
    highTrayFreeBOpen50To0CageRemovedSamples=sweep,
    oneDirectionFiniteDepthProbe=dict(positiveZ=True,segmentZ_mm=[-77,-54],
      XY_mm=rays,samples=view,markerMissingAt0=pin_missing,
      depthPatternIsNotAnAcceptanceThreshold=True,physicalSightlineCalibrationAndRetentionProven=False),
    hardwareCommandsIssued=0),indent=2))
