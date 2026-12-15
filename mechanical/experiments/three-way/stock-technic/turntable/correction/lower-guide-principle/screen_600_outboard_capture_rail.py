#!/usr/bin/env python3
"""Stock 11L/15L explorations to gain external attachment positions without claiming a load path."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np

def main():
 a=argparse.ArgumentParser();a.add_argument('frozen_600_source',type=Path);a.add_argument('output',type=Path);arg=a.parse_args();sys.path.insert(0,str(arg.frozen_600_source.resolve()));
 import build_572_four_point_preload_trial as o
 from native_check import bounds,crossing
 from verify_opposed_machine_envelope import hull
 from build_551_return_cup_keeper import cube_box,exact_box_tri
 S,*_=o.lay();b=o.b;b.ac.N=S;ids=[k for k,n in S.items() if n.get('meshId')];assert len(ids)==600
 J="""const m=require('./mechanism'),s=m.initial();const g=(c,j,y)=>m.geom({...s,crank:c,jaw:j,deckDeg:y}); console.log(JSON.stringify({held:Array.from({length:46},(_,i)=>g(i*2,0,90)),release:Array.from({length:25},(_,i)=>g(90,.5*i,90)),empty:Array.from({length:46},(_,i)=>g(90-2*i,12,90)),stowedYaw:Array.from({length:25},(_,i)=>g(0,12,15*i)), stow:[g(0,12,90),g(90,12,90)]}));"""
 P=json.loads(subprocess.check_output(['node','-e',J],cwd=b.td));V=[];D={}
 configs=[('32525',11),('32278',15)]
 for k,n in configs:
    for sign in (-1,1):
       Q=dict(id=f'{k}-{sign:+}',parent='frame',partId=k,meshId=k+'.dat',position=[0.,-28.,32.*sign],quaternion=o.d.rot('y',90));T=b.mv(Q,S);mn,mx=bounds(T);V.append((Q['id'],n,sign,T,mn,mx));
 roots=[hull(S[k]) if k not in ('motor-table','motor-rocker') else (b.ac.tris('99550c01.dat')@b.ac.c.a.CV).reshape(-1,3) for k in ids];
 for phase,poses in P.items():
    D[phase]={}
    for fi,p in enumerate(poses):
       p['jaw_gear']=p['jaw_left']*30/3.2;cache={};trans=[b.ac.transform(S[k],cache,p) for k in ids];bd=np.asarray([bounds(v@Q.T+t) for v,(Q,t) in zip(roots,trans)]);nom={}
       for rail,length,sign,T,lo,hi in V:
          if phase=='stow':Z=np.linspace(0,48,97)
          elif phase=='stowedYaw':Z=[48.]
          else:Z=[0.]
          D[phase].setdefault(rail,{})
          for u in Z:
             shift=np.array([0,0,u*sign]); aa,hh=lo+shift,hi+shift
             hitids=np.flatnonzero(np.maximum(aa-bd[:,1,:],bd[:,0,:]-hh).max(1)<-1e-7)
             for j in hitids:
                k=ids[j]
                if k in D[phase][rail]:continue
                if k not in nom:nom[k]=b.mv(S[k],S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None)
                if q:=crossing(T+shift,nom[k]):D[phase][rail][k]={'stock_length':length,'seat_yaw_deg':p['table'],'station':fi,'geometry_crank_deg':p['crank'],'rail_withdraw_mm':float(u),'real_native_part':k,'part_file':S[k]['meshId'],'witness_xyz_mm':q}
    print(phase,{k:(len(w),next(iter(w.items()),None)) for k,w in D[phase].items()},flush=True)
 arg.output.write_text(json.dumps({'physicalAcceptance':False,'hardwareRelease':False,'N_minus_one':False,'scope':'Unattached original 11L and 15L cross rails only. Coupler + drive + turntable original machine meshes are checked at the listed nominal states. Cannot be used as a working catcher, no true support frame, pin retention, held cube acceptance, load or stops. Repeated mesh intersection rejects the specific trajectory.', 'real_frozen_600':'2ab1e370aaf993b19829c6c44450ec9c0934828c','motion_samples':{k:len(v) for k,v in P.items()},'native_part_witnesses':D},indent=2)+'\n')
if __name__=='__main__':main()
