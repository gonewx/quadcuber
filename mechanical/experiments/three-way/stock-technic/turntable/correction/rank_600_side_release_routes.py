#!/usr/bin/env python3
"""Native OEM rail/install route screen. Bare loose beams are not a catch."""
from functools import lru_cache
import itertools,json,os
import numpy as np
from native_check import crossing,bounds
from build_551_return_cup_keeper import cube_box,exact_box_tri,hull
from screen_600_detachable_bench_catch import b,d,lay,poses,H,Z

OUT=H.parent/'catch-n4'
STOCK_ROW=(32524,32525,32278)
RAIL_POSE=(('holes_along_Y',Z),('holes_along_Z',[.5,.5,.5,.5]))

def scanner(phase_stride=3):
    S,*_=lay()
    state=poses()
    rows=[(phase,i,r['p'],cube_box(r['c'],r['r'])) for phase,data in state.items() if phase!='installed_full_yaw_explicit_negative' for i,r in enumerate(data) if i%phase_stride==0 or i==len(data)-1]
    ids=sorted(k for k,t in S.items() if t.get('meshId'))
    raw={k:hull(S[k]) for k in ids}
    L=[];U=[]
    b.ac.N=S
    for phase,i,p,cube in rows:
        cc={};ss=[]
        for a in ids:
            q,t=b.ac.transform(S[a],cc,p);v=raw[a]@q.T+t
            ss.append((v.min(0),v.max(0)))
        l,u=zip(*ss);L.append(l);U.append(u)
    A,B=np.asarray(L),np.asarray(U)
    @lru_cache(maxsize=900)
    def geo(r,j):
        k=ids[j]
        return b.mv(S[k],S,rows[r][2],k='99550c01.dat' if k in ('motor-table','motor-rocker') else None)
    def trace(m):
        a0,b0=bounds(m);matches=np.where(np.maximum(a0-B,A-b0).max(2)<-1e-7);static=set()
        for r,j in zip(*matches):
            phase,i,p,c=rows[r]
            if S[ids[j]]['parent']=='frame':
                if j in static:continue
                static.add(j)
            if w:=crossing(m,geo(r,j)):
                return dict(phase=phase,pose_index=i,name=ids[j],xyz_mm=w)
        for phase,i,p,C in rows:
            if np.maximum(a0-C[1],C[0]-b0).max()<-1e-7 and (w:=exact_box_tri(m,C)):
                return dict(phase=phase,pose_index=i,name='carried_or_seated_cube',xyz_mm=w)
        return None
    def release(m,vec):
        a0,b0=bounds(m)
        off=np.arange(0,65,1)[:,None]*np.asarray(vec)
        bad={}
        check=[0,len(rows)-1]
        for r in check:
            phase,i,p,C=rows[r]
            possible=np.where(np.maximum(a0+off[:,None,:]-B[r],A[r]-b0-off[:,None,:]).max(2)<-1e-7)
            for t,j in zip(*possible):
                if w:=crossing(m+off[t],geo(r,j)):
                    bad[phase]=dict(out_mm=float(t),name=ids[j],xyz_mm=w);break
            if phase not in bad:
                for t in range(len(off)):
                    if np.maximum(a0+off[t]-C[1],C[0]-b0-off[t]).max()<-1e-7 and (w:=exact_box_tri(m+off[t],C)):
                        bad[phase]=dict(out_mm=float(t),name='parked_cube',xyz_mm=w);break
        return bad
    def drops(m):
        a,h=bounds(m)
        return [i for i,row in enumerate(state['held_flip'][::3])
                if (C:=cube_box(row['c'],row['r']))[0][2]<h[2] and C[1][2]>a[2] and C[0][0]<h[0] and C[1][0]>a[0] and C[1][1]>a[1]]
    return S,trace,release,drops

def main():
    S,trace,release,drops=scanner()
    rows=[]
    light=bool(os.environ.get('QC_CATCH_QUICK'))
    ys=(-28,-32,-36,-40) if light else (-28,-32,-36,-40,-44,-48,-56,-64)
    zs=(32,40) if light else (28,32,36,40,44,48,56)
    xyz=(0,) if light else (0,8,-8)
    for p,(pose,q),x,y,z,s in itertools.product(STOCK_ROW,RAIL_POSE,xyz,ys,zs,(-1,1)):
        k=dict(id='CATCH-native-test',parent='frame',partId=str(p),meshId=f'{p}.dat',position=[x,y,z*s],quaternion=q)
        m=b.mv(k,S)
        r={'part':p,'orientation':pose,'xyz_mm':k['position']}
        r['geometry_first_hit']=trace(m)
        if r['geometry_first_hit'] is None:
            r['release_64mm_one_piece_candidates']={label:release(m,v) for label,v in (('Xplus',[1,0,0]),('Xminus',[-1,0,0]),('Zout',[0,0,s]))}
            r['hypothetical_61_vertical_AABB_overlap_only']=drops(m)
            print('bare rail',p,pose,x,y,z*s,'directions',[(q,len(hit)) for q,hit in r['release_64mm_one_piece_candidates'].items()],'AABB-only count',len(r['hypothetical_61_vertical_AABB_overlap_only']),flush=True)
        rows.append(r)
    OUT.mkdir(exist_ok=True,parents=True)
    R={'bare_rail_only_not_a_device':True,'physicalAcceptance':False,'automaticPoweredRelease':False,'strict_native_meshes_with_oem_motor_case_submodel':True,'quick':light,'trace_pose_stride':3,'manual_linear_sample_mm':1,'immovable_rail_trials':len(rows),'trials':rows}
    outfile=OUT/('600-side-catch-route-quick.json' if light else '600-side-catch-route-grid.json')
    outfile.write_text(json.dumps(R,indent=2)+'\n')
    print(outfile,len(rows),sum(r['geometry_first_hit'] is None for r in rows),flush=True)
if __name__=='__main__':main()
