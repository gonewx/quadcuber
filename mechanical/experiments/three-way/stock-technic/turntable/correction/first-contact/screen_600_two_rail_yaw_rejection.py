#!/usr/bin/env python3
"""Fail-fast check of two unmounted pair layouts in the required full seated-yaw motion, original 600 CAD."""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

def main():
 a=argparse.ArgumentParser();a.add_argument('frozen_600_source',type=Path);a.add_argument('output',type=Path);arg=a.parse_args();sys.path.insert(0,str(arg.frozen_600_source.resolve()));
 import build_572_four_point_preload_trial as o
 from native_check import bounds,crossing
 from verify_opposed_machine_envelope import hull
 S,*_=o.lay();b=o.b;b.ac.N=S
 ids=[k for k,n in S.items() if n.get('meshId')];assert len(ids)==600
 J="""const m=require('./mechanism'),s=m.initial();console.log(JSON.stringify(Array.from({length:25},(_,i)=>m.geom({...s,crank:0,jaw:12,deckDeg:15*i}))));"""
 poses=json.loads(subprocess.check_output(['node','-e',J],cwd=b.td));V=[]
 layouts={'same-Y-28':[-28,-28],'stagger-Y-28-32':[-28,-32]}
 for layout,Y in layouts.items():
    for sign,y in zip((-1,1),Y):
       Q=dict(id=f'rail_{sign:+}',parent='frame',partId='32524',meshId='32524.dat',position=[0.,float(y),32.*sign],quaternion=o.d.rot('y',90));K=b.mv(Q,S);mn,mx=bounds(K); V.append((layout,Q['id'],Q['position'],K,mn,mx));
 roots=[hull(S[k]) if k not in ('motor-table','motor-rocker') else (b.ac.tris('99550c01.dat')@b.ac.c.a.CV).reshape(-1,3) for k in ids];
 findings={k:{} for k in layouts}
 for fi,p in enumerate(poses):
    p['jaw_gear']=p['jaw_left']*30/3.2;cache={};trans=[b.ac.transform(S[k],cache,p) for k in ids];bd=[bounds(v@Q.T+t) for v,(Q,t) in zip(roots,trans)];nom={};
    for layout,rail,xyz,T,lo,hi in V:
       for j,(mn,mx) in enumerate(bd):
          k=ids[j];tag=rail+'/'+k
          if tag in findings[layout] or np.maximum(lo-mx,mn-hi).max()>=-1e-7:continue
          if k not in nom:nom[k]=b.mv(S[k],S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None)
          if q:=crossing(T,nom[k]):findings[layout][tag]={'rail_xyz_mm':xyz,'seat_yaw_deg':p['table'],'station':fi,'real_native_part':k,'part_file':S[k]['meshId'],'witness_xyz_mm':q}
 assert all(findings.values())
 arg.output.write_text(json.dumps({'physicalAcceptance':False,'hardwareRelease':False,'N_minus_one':False,'native_600_source':'2ab1e370aaf993b19829c6c44450ec9c0934828c','all_frozen_600_renderable_instances':len(ids),'true_seated_yaw_nominal_samples':len(poses),'scope':'Unfitted OEM 32524 paired rail stock mesh vs all original stock shapes, no cube was used to reject either option. At least one actual machine collision is sufficient for HOLD. Not a continuous geometric pass; not a physical test.', 'rejected_layouts':findings},indent=2)+'\n')
 print({n:(len(h),min(v['station'] for v in h.values())) for n,h in findings.items()},flush=True)
if __name__=='__main__':main()
