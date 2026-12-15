#!/usr/bin/env python3
"""Upper external thrust saddle: native front/rear foundations, no lower lock claimed."""
import itertools,json,sys,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from bottom_D_external_geometry import candidates
from native_check import bounds,crossing
X=d.rot('z',90);Y=d.rot('y',90)
def build(lower_x=72,foot_x=64):
 S,*_=lay()
 assert sum(bool(n.get('meshId')) for n in S.values())==600
 for f in (H/'assets').glob('*.dat'): b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 A=[];M={}
 def a(k,n,xyz,q=None):
  S[k]=dict(id=k,parent='frame',meshId=str(n)+'.dat',partId=str(n),position=list(xyz),quaternion=q or d.I,color=72,includeInBom=True)
  A.append(k)
 def fit(pin,*t,kind):
  for k in t:M[frozenset((pin,k))]=kind
 a('UB16-lower-64179',64179,[lower_x,-88,32],X)
 a('UB16-upper-64179',64179,[64,-56,32],X)
 for z,here in ((0,8),(48,56)):
  e=f'UB16-base-6536-{z}';p=f'UB16-base-seat-2780-{z}';j=f'UB16-base-cross-4519-{z}'
  a(e,6536,[foot_x,-104,here],d.rot('x',90))
  a(p,2780,[foot_x,-108,z],X);fit(p,e,f'fix-underpan-right-{z}',kind='direct native Z-separated machine Y-bores')
  mid=(lower_x+foot_x)/2; a(j,4519,[mid,-104,here]);fit(j,e,'UB16-lower-64179',kind='axle through original key and original pin bore')
  for side in (mid-10,mid+10):
   t=f'UB16-base-fitted-bush-{z}-{side}';a(t,'32123a',[side,-104,here],Y);fit(j,t,kind='nominal key fit, not credited as axial positive')
  r=f'UB16-frame-pair-2780-{z}';a(r,2780,[(lower_x+64)/2,-72,here]);fit(r,'UB16-lower-64179','UB16-upper-64179',kind='two real facing transverse mounting holes')
 for sx in (56,72):
  a(f'UB16-earth-ear-{sx}',32316,[sx,-40,16],X)
 for z in (8,24):
  p=f'UB16-ear-6558-{z}';a(p,6558,[64,-40,z]);fit(p,'UB16-earth-ear-56','UB16-upper-64179','UB16-earth-ear-72',kind='three real transverse holes on stock 64179 return')
 n='UB16-captive-top-axle';a(n,15462,[65.8,-40,0],d.rot('y',180))
 for sx in (56,72):fit(n,f'UB16-earth-ear-{sx}',kind='rotating axle through an OEM round bore, tight nominal model not friction or physical fit')
 y='UB16-top-strike-32123a';a(y,'32123a',[48.8,-40,0],Y);fit(n,y,kind='geometric test ring only; physically captive driving axis not implied by key fit')
 c='UB16-top-outer-bush';a(c,'32123a',[78,-40,0],Y);fit(n,c,kind='outside axial keeper is only nominal and non-positive, do not clear')
 return S,A,M
def main():
 lower=56 if '--shifted-lower' in sys.argv else 72
 foot=48 if '--shifted-foot' in sys.argv else 64
 S,A,fit=build(lower,foot)
 p={'table':90.,'drive':8.5-270.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 T={k:b.mv(n,S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId')}
 L={k:bounds(v) for k,v in T.items()};D={}
 for k in A:
  for j in candidates(T[k],L):
   if k==j or j in A and j<k:continue
   if q:=crossing(T[k],T[j]):D[k+' + '+j]=dict(witness=q,native_mating_fit_if_intended=fit.get(frozenset((k,j))))
 print([(k,v) for k,v in D.items() if not v['native_mating_fit_if_intended']],flush=True)
 o={'physicalAcceptance':False,'automaticPoweredRelease':False,'candidate_upper_only':True,
 'native_force_return_seed_rows':['fix-underpan-right-0','fix-underpan-right-48'],'support_assembly_complete_and_rated':False,
 'trial_native_parts':{k:S[k] for k in A},'actual_strict_nominal_90_pose':D,
 'undesired_hard_narrow_count':sum(not a['native_mating_fit_if_intended'] for a in D.values()),
 'uppercase_X_shaft_flange_lateral_displacement_not_fully_captured':True,
 'scope':'Unchanged OEM ground through 2 true baseline Z-separated drilled rows, digital local candidate only. Rigid stop exists only when positive capture/annulus/strength/assembly and no internal interferences are independently established. Pending entirely separate lower stop; no physical axial acceptance, no rubbing claim.'}
 (H/f'600-D-upper-bridge-native-return-lower{lower}-foot{foot}-rocker0.json').write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':main()
