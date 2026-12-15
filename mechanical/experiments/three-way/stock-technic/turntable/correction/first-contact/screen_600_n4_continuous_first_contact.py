#!/usr/bin/env python3
"""Independent continuous N4 + existing cup first-touch audit at 61 genuine linkage poses."""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from vertical_sat import first_translation

def main():
 a=argparse.ArgumentParser();a.add_argument('n4_source',type=Path);a.add_argument('output',type=Path);arg=a.parse_args();sys.path.insert(0,str(arg.n4_source.resolve()));
 import build_600_front_release_cradle as n4
 from native_check import bounds
 from build_551_return_cup_keeper import cube_box
 S,G,M,L,U=n4.build();b=n4.b
 assert len(G[1])==65 and sum(bool(n.get('meshId')) for n in S.values())==665
 P=n4.poses()['held_flip'][::3];assert len(P)==61
 p0=P[0]['p'];
 T={k:b.mv(n,S,p0,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and n['parent'] in ('frame','table')};
 A={k:bounds(t) for k,t in T.items()};
 def group(k):
  if k in (L,U):return 'catch_surfaces'
  if k in G[1]:return 'other_catch_frame'
  if k.startswith('seat-') and not k.startswith('seat-angle-') or k.startswith('bottom-lip-') and 'anchor' not in k:return 'cup_surfaces'
  return 'other_fixed_mechanism'
 C={};formats=[(0.,0.),(0.,-.02),(0.,-1.),(0.,1.),(0.,-3.),(0.,3.),(0.,-8.),(0.,8.)]
 for x,z in formats:
  D=[]
  for i,row in enumerate(P):
   center=np.asarray(row['c'])+[x,0,z];lo,hi,_=cube_box(center,row['r']);ph=math.radians(row['r']);c,s=math.cos(ph),math.sin(ph);R=np.array([[1,0,0],[0,c,-s],[0,s,c]]);V=np.array([0,-1,0])@R
   work=[]
   for k,(a,h) in A.items():
    if np.maximum(a-hi,lo-[0,105,0]-h).max()>1e-8:continue
    e=first_translation((T[k]-center)@R,V,28.,105.)
    if e is not None:work.append((round(e,8),group(k),k))
   work.sort();pick=lambda w:[{'step_mm':e,'class':G,'id':n} for e,G,n in w]
   nearest={j:pick([u for u in work if u[1]==j][:4]) for j in ('catch_surfaces','other_catch_frame','cup_surfaces','other_fixed_mechanism')}
   D.append({'index_0p5deg':3*i,'crank_deg':1.5*i,'cube_center_xyz_mm':center.tolist(),'nearest_of_each_type':nearest,'first_1e_5mm_hardware_contacts':pick([e for e in work if e[0]<=work[0][0]+1e-5]),'gap_to_first_intended_mm':next((k[0] for k in work if k[1] in ('catch_surfaces','cup_surfaces')),None)})
  C[f'x{x:+.2f}_z{z:+.2f}']=D
  rc=sum(bool(x['nearest_of_each_type']['catch_surfaces']) for x in D);cl=sum(any(k['class']=='cup_surfaces' for k in y['first_1e_5mm_hardware_contacts']) for y in D);fc=sum(any(k['class']=='catch_surfaces' for k in y['first_1e_5mm_hardware_contacts']) for y in D);ot=sum(not any(k['class'] in ('catch_surfaces','cup_surfaces') for k in y['first_1e_5mm_hardware_contacts']) for y in D)
  print(f'x{x:+.2f}_z{z:+.2f}',rc,'N4 intersection (not necessarily first), cup-first',cl,'N4-first',fc,'no intended first',ot,'Endpoints',[[e['step_mm'],e['class'],e['id']] for i in (0,-1) for e in D[i]['first_1e_5mm_hardware_contacts'][:2]],flush=True)
 arg.output.write_text(json.dumps({'physicalAcceptance':False,'N_minus_one':False,'scope':'600 CAD with independent fixed 65 part N4. Continuous straight gravity travel at each sampled frozen 56mm cube pose. Includes N4 structure, base fixed nodes and existing Y-axis cup; excludes moving gripper contact, spin, grip rebound or guide load. CAD contact is not capture. Signed offsets illustrative only.', 'series':C},indent=2)+'\n')
if __name__=='__main__':main()
