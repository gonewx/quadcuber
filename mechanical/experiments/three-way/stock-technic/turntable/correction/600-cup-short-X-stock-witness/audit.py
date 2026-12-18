#!/usr/bin/env python3
"""600 only: two square-mouth stock short guides, empty assembly and relative lower-slab geometry."""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
asrc=argparse.ArgumentParser();asrc.add_argument('source',type=Path); args=asrc.parse_args()
sys.path.insert(0,str(args.source.resolve()))
import build_572_four_point_preload_trial as o
from native_check import crossing,bounds
S,*_=o.lay();B=o.b
P={'table':0,'drive':0,'crank':0,'jaw_left':0,'jaw_right':0,'jaw_gear':0}
PO={**P,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
ids=[k for k,n in S.items() if n.get('meshId')]; assert len(ids)==600
mom=lambda a:np.rint(Rotation.from_euler('y',a,degrees=True).as_matrix())
Ry=lambda a:Rotation.from_euler('y',a,degrees=True).as_matrix()
Xroot=np.rint(Rotation.from_euler('z',90,degrees=True).as_matrix())
K=mom(-90)
V={k:B.mv(S[k],S,P,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k in ids}
U={k:B.mv(S[k],S,PO,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k in ids}
cup={k:v for k,v in V.items() if S[k]['parent']=='table'}; assert len(cup)==24
old=V['motor-drive-axle']; change=[0.,-4.8,0.]
assert abs(float(old[:,:,1].max())+40.2)<1.e-8
lowered=old+change;assert abs(float(lowered[:,:,1].max())+45.)<1.e-8
def native(n,v,O):
  z={'id':'study','parent':'frame','partId':n,'meshId':n+'.dat','color':462,'position':np.asarray(v).tolist(),'quaternion':Rotation.from_matrix(O).as_quat().tolist()}
  return B.mv(z,S,P)
def makecache(U):
  ks=list(U);B0=np.asarray([bounds(U[k]) for k in ks]);return ks,B0[:,0],B0[:,1]
def hits(T,U,C=None):
  ks,a,b=makecache(U) if C is None else C;l,h=bounds(T);out={}
  for i in np.flatnonzero(np.maximum(l-b,a-h).max(1)<-1.e-7):
    k=ks[i]
    if (x:=crossing(T,U[k])) is not None:out[k]=np.asarray(x).round(8).tolist()
  return out
def clip(P,i,v,sign):
  if not P:return []
  out=[];p=P[-1];s=(p[i]-v)*sign>=0
  for q in P:
    t=(q[i]-v)*sign>=0
    if s!=t:out.append(p+(q-p)*((v-p[i])/(q[i]-p[i])))
    if t:out.append(q)
    p,s=q,t
  return out
def slab(T,x=0.,z=0.,a=0.):
  M=Ry(a);lo,hi=np.array([-28+x,-28,-28+z]),np.array([28+x,-28/3,28+z]);W=T@M if a else T
  for v in W[((W.min(1)<hi-1.e-7)&(W.max(1)>lo+1.e-7)).all(1)]:
    p=list(v)
    for i in range(3):
      p=clip(clip(p,i,lo[i],+1),i,hi[i],-1)
      if not p:break
    if p:
      t=np.mean(p,0)
      if ((t>lo+1.e-7)&(t<hi-1.e-7)).all():return (t@M.T).round(8).tolist()
  return None
def along_axis(T,p0):
  a=(T-np.asarray(p0))[:,:,[1,0,2]]
  def ray(y,z):
     v=a[:,:,1:]-[y,z];p=v[:,1]-v[:,0];q=v[:,2]-v[:,0];d=p[:,0]*q[:,1]-p[:,1]*q[:,0];good=abs(d)>1.e-10
     den=np.where(good,d,1.);u=(-v[:,0,0]*q[:,1]+v[:,0,1]*q[:,0])/den;w=(-p[:,0]*v[:,0,1]+p[:,1]*v[:,0,0])/den
     ids2=good&(u>1.e-6)&(w>1.e-6)&(u+w<1-1.e-6)
     return np.unique(np.around(a[ids2,0,0]+u[ids2]*(a[ids2,1,0]-a[ids2,0,0])+w[ids2]*(a[ids2,2,0]-a[ids2,0,0]),7)).tolist()
  return {'centre':[ray(*x) for x in ((.081,.123),(-.127,.091),(.213,.371))],
    'annulus':[ray(2.7*math.cos(x),2.7*math.sin(x)) for x in (.221,.81,1.65,2.27,2.9,3.58,4.1,4.92,5.62,6.03)]}
new={};st={};build={};poseNew=V|{'motor-drive-axle':lowered};pOpen=U|{'motor-drive-axle':U['motor-drive-axle']+change}
for side in (-1,1):
  Q=mom(0 if side==1 else 180);prefix=str(side)+':'
  mm={prefix+'guide':native('32140',Q@[32.,-24.,24.],Q),prefix+'middle':native('60483',Q@[32.,-32.,0.],Q@K)}
  mm|={prefix+f'pin{x}':native('6558',Q@[x,-32.,0.],Q@Xroot) for x in (32.,40.)}
  q0={k:hits(v,V) for k,v in mm.items()}; q1={k:hits(v,poseNew) for k,v in mm.items()}
  root='bottom-lip-anchor-24-32' if side>0 else 'bottom-lip-anchor--24--32'
  assert not q1[prefix+'guide'] and not q1[prefix+'middle']
  assert set(q1[prefix+'pin32.0'])==set(q1[prefix+'pin40.0'])=={root}
  assert ('motor-drive-axle' in q0[prefix+'pin40.0'])==(side>0)
  r={};lips={}
  for x in (32.,40.):
    for j,k in ((-40.,root),(-32.,prefix+'middle'),(-24.,prefix+'guide')):
      h=along_axis((V|mm)[k],Q@[x,j,0.]);assert not any(h['centre']) and sum(bool(ray) for ray in h['annulus'])>=7,(side,x,j,k,h);r[str(x)+'/'+k]=h
    M=Q@Xroot;c=Q@[x,-32.,0.];T=(mm[prefix+f'pin{x}']-c)@M;R=np.linalg.norm(T[:,:,1:],axis=2).max(1)
    for sign in (-1,1):
      L=T[(R>2.42)&((sign*T[:,:,0]).max(1)<-11.199999)];assert len(L)==104
      h=hits((L+[sign*.01,0,0])@M.T+c,(poseNew|mm))
      # exclude the original same rigid pin's self-reference, not a foreign pair
      h={k:v for k,v in h.items() if k!=prefix+f'pin{x}'}
      assert set(h)==({root} if sign>0 else {prefix+'guide'}),(x,sign,h)
      lips[str(x)+':'+str(sign)]=h
  new.update(mm)
  st[str(side)]={'exactCupRootsAndThreeTrueStockSeatLevels':r,'fourNativeShoulderContactProbesGeometricOnly':lips,'beforeAxialRedesign':q0,'conditionalModelLoweredAxleOnly':q1}
  # Template: q12 empty diagnostic pose only; do not imply that a real A can reach it.
  options={}
  for name,direction,strictMate in (('middle',np.array([side,0.,0.]),set()),
                                    ('guide',np.array([0.,1.,0.]),set()),
                                    ('pin32.0',np.array([0.,1.,0.]),{root,prefix+'middle',prefix+'guide'}),
                                    ('pin40.0',np.array([0.,1.,0.]),{root,prefix+'middle',prefix+'guide'})):
    k=prefix+name; T=mm[k]; f={**pOpen}
    if name!='middle':f[prefix+'middle']=mm[prefix+'middle']
    if name.startswith('pin'):f[prefix+'guide']=mm[prefix+'guide']
    cached=makecache(f); known={};bad={}
    for i in range(257):
      d=64.-i*.25; j=hits(T+d*direction,f,cached)
      for n,v in j.items():
        row=known if n in strictMate else bad
        if n not in row:row[n]={'remainingDistanceMm':d,'XYZmm':v}
    options[name]={'reverseSamePathAfterPinsRemoved':True,'samples':257,'expectedActualSnapPress':known,'strictForeign':bad}
  build[str(side)]=options
fixed={k:v for k,v in poseNew.items() if k not in cup and k!='pinion-20'};bc=makecache(fixed)
sweep={}
for i in range(721):
  a=-180+i*.5; W=Ry(a)
  for k,T in new.items():
    q=hits(T@W.T,fixed,bc)
    for n,P0 in q.items():
      if k+'/'+n not in sweep:sweep[k+'/'+n]={'firstSampleDeg_from_negative180':a,'XYZmm':P0}
clearAxleY=min(v[:,:,1].min() for v in new.values())-lowered[:,:,1].max()
clearSeamY=-28/3-max(v[:,:,1].max() for v in new.values())
assert (clearAxleY,float(np.around(clearSeamY,8)))==(1.,10.66666667)
relative={}
for x,z in ((0.,0.),(-8.,0.),(8.,0.),(-.4,0.),(.4,0.),(-.41,0.),(.41,0.),(0.,-.4),(0.,.4),(0.,-.41),(0.,.41)):
  old={k:w for k,T in cup.items() if (w:=slab(T,x,z))is not None};n={k:w for k,T in new.items() if (w:=slab(T,x,z))is not None}
  relative[f'{x}/{z}']={'oldCup':old,'newShortGuides':n}
  if abs(x)>=.41:assert f'{-1 if x<0 else 1}:guide' in n and not old,(x,z,old,n)
  if abs(x)==.41:assert len(n)==1,(x,z,n)
  if abs(z)>.4:assert len(old)==1 and not n
  if abs(x)<=.4 and abs(z)<=.4:assert not old and not n
signed={}
for sg in (-1,1):
  for i in range(251):
     a=sg*.01*i
     j={k:pt for k,T in (cup|new).items() if (pt:=slab(T,a=a))is not None}
     if j:
       signed[str(sg)]={'idealLastUnhitSampleDeg':round(a-sg*.01,4),'firstTypedLowerSlabReactionSampleDeg':a,'nativePartFaces':j};break
assert len(signed)==2
# Independent fallback: assemble both short guides on loose original cup; then
# move the whole assembly through the original front approach. Do not blend
# these two actual stages into one fictitious vertical route.
separate={}
for side in (-1,1):
    key=str(side)+':'; notes={}
    root='bottom-lip-anchor-24-32' if side>0 else 'bottom-lip-anchor--24--32'
    for name in ('middle','guide','pin32.0','pin40.0'):
        foreign={}; intended={}; allowed={root,key+'middle',key+'guide'} if name.startswith('pin') else set()
        T=new[key+name]; F=cup|({key+'middle':new[key+'middle']} if name!='middle' else {})|({key+'guide':new[key+'guide']} if name.startswith('pin') else {});cache=makecache(F)
        for i in range(129):
            y=32-.25*i;v=hits(T+[0,y,0],F,cache)
            for k,hit in v.items():
                tab=intended if k in allowed else foreign
                if k not in tab:tab[k]={'remainingMm':y,'XYZmm':hit}
        notes[name]={'samples':129,'strictForeign':foreign,'knownSnapFitContactsOnly':intended}
    separate[str(side)]=notes
# This setup only reuses the +8.5 degree CAD test phase, not the original
# high axle or any physical adjustment/calibration step.
phase={**PO,'drive':8.5}
train={k:B.mv(S[k],S,phase,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k in ids if k not in cup}
train['motor-drive-axle']=train['motor-drive-axle']+change
cacheTrain=makecache(train);stack=cup|new
coarse={}
for y in (16.,32.,48.,64.):
    q={}
    for k,T in stack.items():
      for n,w in hits(T+[0,y,0],train,cacheTrain).items():q[k+'/'+n]=w
    coarse[str(y)]=q
routes={}
for mode,points in (
    ('frontZplus144_to_center_stayY16',[(0.,16.,144.-.5*i) for i in range(289)]),
    ('center_then_lower16_Y_to_seat',[(0.,16.-.25*i,0.) for i in range(65)])):
    ns={};origin={}
    for j,p0 in enumerate(points):
       for k,T in stack.items():
          for n,w in hits(T+p0,train,cacheTrain).items():
             z=k+'/'+n;tab=origin if z=='rotating-ring/fixed-ring' else ns
             if z not in tab:tab[z]={'digitalOffsetMm':p0,'XYZmm':w,'firstSampleIndex':j}
    routes[mode]={'samples':len(points),'knownRingInterface':origin,'strictOtherPairs':ns}
print(json.dumps({'status':'HOLD_MATCHED_CUP_ROOTS_NEW_SHORT_LOWER_FENCES_WITH_CONDITIONAL_LOW_DRIVE_AXIS_ONLY',
 'newPartsBothSides':{'32140':2,'60483':2,'6558':4},'modelRootAndDatum':'600 native tree requiring 600 original instances; cup Y−28, world D is −Y',
 'alternativeEmptyAssemblyOffRobotThenFrontBeforeVertical':{'sourceAssumptions':'Native 600 ballasted hold pose approximated q12, B0, +8.5 trial gear, lowered original axle, no machine actions','cupSeparate':separate,'topDownContrasts':coarse,'denseStagedApproach':routes},
 'sameCupRootNominalFitsAndDifferentOriginalVerticalAxleStates':st,'emptyInstallStagedTemporaryQ12CADOnly':build,
 'signedNewPartsVsActualOldStationaryThru721SamplesWithout20T':sweep,
 'continuousNewMovingAddonsYLowerBoundToAxleTopProposedMm':clearAxleY,'continuousNewMovingAddonsYGapBelowD_SeamMm':clearSeamY,
 'idealLowerSlabTranslationChecks':relative,'idealRelativeSignedAngularInitialReactionNotRetainUpper':signed,
 'limits':'Same original drivetrain nominal gear phase hard rejection remains. Output geometry with axis top -45 is only a conditional stock relocation, not a built or approved axle box. A partial stop/root path, seated weight and signed bottom reactions never prove static upper clamp reaction, axial down-hold, fault stop, no slip, or actual powered progress. Snap loads, coupling and real clearance remain unmeasured.'},indent=2))
