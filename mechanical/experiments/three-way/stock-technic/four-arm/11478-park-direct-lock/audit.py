#!/usr/bin/env python3
"""Native removable keeper eye and independent 2-root keyed fork, no lower-rail provenance."""
import argparse, hashlib, importlib.util, json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='17fb1fe475e6b934456e849712d245ff27ed34223c9231504dcdd588161953b7'
VENUES={'dock-U24':(24.,(32.,40.,48.,56.)),'dock-U32':(32.,(32.,40.,48.,56.))}
SAFE_ANGLES=(6.25,10.,14.75)
PIN_IDS=('32062','4519','32002','32054','24316','43093','3673')
W_IN=.2
def load(root):
    q=root/'qc-four-arm-11478-relaxed-roll-roof'
    def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    assert sha(q/'SHA256SUMS')==PARENT
    for line in (q/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1);assert sha(q/n)==h
    p=importlib.util.spec_from_file_location('prior_roof',q/'audit.py')
    u=importlib.util.module_from_spec(p);p.loader.exec_module(u)
    return u
def mount(S,side):
    return f'keeper-tower{side:+}'if abs(S)==24 else f'key-tower{32*side:+}-W8'
def motion(a,c,o,H,scene,fit,angles=(1,-1)):
    e={}
    for direction in angles:
        failed=[]; first_from_service=None
        for i in range(0,161):
            q=round(direction*i*W_IN,6)
            r=o.moved(H,q*Z)
            hit=a.observe(c,r,scene|r,fit,limit=4)
            if hit:failed.append(dict(offset_W_mm=q,hard=hit))
        if failed:first_from_service=failed[-1]
        e[str(direction)]=dict(samples=161,first_from_service=first_from_service,
          first_from_seated=failed[0]if failed else None, number_hard_poses=len(failed))
    return e
def single(a,c,m,o,base,bank,fit,d,side):
    # Exact fixed root W8; W12 front shoulder is the stock full-thickness interface.
    r=[]
    native_hole_center=[side*(32.-8.*np.cos(np.deg2rad(10))),d+40.-8.*np.sin(np.deg2rad(10))]
    for _,(u,vv)in VENUES.items():
      for v in vv:
       for n in PIN_IDS:
        for clock in (0.,45.,90.,135.):
         for facing in (-1,1):
          name='direct-pin';HOST=mount(u,side)
          T=c.F.rz(clock)@np.column_stack([facing*Z,X,facing*Y])
          h={name:a.shape(m,n,[side*u,d+v,12.],T)}
          rf=fit|{name:{HOST}}
          st=a.observe(c,h,base|bank[10.]|h,rf,limit=4)
          if st:hold=None
          else:
            hi10=bank[10.]
            hold=[a.observe(c,h,bank[ag],{},limit=2)for ag in(-90.,6.25,14.75)]
          r.append(dict(axis_UV=[side*u,d+v],part=n,W_shoulder=12.,sign_X_axis_to_W=facing,clock_deg=clock,
              same_authored_fixed_round_host=HOST,first_nominal_10deg_hard=st,rocker_only_sample_angles=(-90.,6.25,14.75),
              sample_rocker_hard_if_clear_at_10=hold))
    return dict(target_noncoaxial_free_lug_UV=native_hole_center,
      fixed_U24_coax_error_mm=float(np.linalg.norm(np.asarray(native_hole_center)-[24.*side,d+40.])), candidates=r)
def keyed_fork(a,c,m,o,base,banks,fit,d,side):
    # One native 32056: three actual keyed ends: (0,0), (16,0), (0,16).
    # Pair of true holes on pre-existing U24/U32 40490 towers, front W12 only.
    # No allowed rigid-body rotation after duplicate 43093 keys seated.
    f=[]; forks=[]
    for ux in(-1,1):
      for vx in(-1,1):
       for swapped in(0,1):
        A=ux*(Y if swapped else X);B=vx*(X if swapped else Y)
        R=np.column_stack([A,np.cross(B,A),B])
        assert abs(np.linalg.det(R)-1.)<1e-12
        kset=[0*X,R@(16.*X),R@(16.*Z)]
        for k0 in kset:
         for u,v in [(j,sidev)for j,(_,rr)in [(24,VENUES['dock-U24']),(32,VENUES['dock-U32'])]for sidev in rr]:
          O=np.array([side*u,d+v,14.])-k0
          targets=[O+q for q in kset]
          true_slots=[(int(x),int(y-d))for x,y,z in targets if abs(x)in(24,32) and y-d in(32,40,48,56) and x*side>0]
          if len(true_slots)<2:continue
          if not any(abs(x)==u and y==v for x,y in true_slots):continue
          for target0 in true_slots:
           for target1 in true_slots:
            if target0>=target1:continue
            K='keyed-removable-32056-clasp'
            H={K:a.shape(m,'32056',O,R)};local={}
            for t,(tx,ty)in enumerate((target0,target1)):
                p=f'clasp-key-{t}';T=np.column_stack([-Z,X,-Y])
                H[p]=a.shape(m,'43093',[tx,ty+d,12.],T)
                local[p]={K,mount(abs(tx),side)}
            h=a.observe(c,H,base|banks[10.]|H,fit|local,limit=5)
            public=dict(clip_origin_UVW=O.tolist(),clip_rotation=R.tolist(),two_true_root_axes_UV=[(x,y+d)for x,y in(target0,target1)],first_10deg_hard=h,
               intended_connections={x:sorted(y)for x,y in local.items()})
            key=tuple(O)+tuple(R.ravel())+(target0,target1)
            if key not in f:
                f.append(key);forks.append((public,H,local))
    ans=[]
    for info,H,local in forks:
        if info['first_10deg_hard']:ans.append(info);continue
        hits={str(th):a.observe(c,H,banks[th],{},limit=3)for th in (-90.,6.25,14.75)}
        info['opposite_angle_window_ends_by_native_contact']=hits
        if hits['6.25']and hits['14.75']:
            info['feed_and_reversal_both_axes']=motion(a,c,o,H,base|banks[10.],fit|local)
        ans.append(info)
    return ans
def one(U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,N,fit=J.build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:p for k,p in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    B0=R|G|N|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T,-.4*Y)
    common={}
    for side in(-1,1):
        def bw(th):
            r=J.guard(a,o,c,m,d,(th,th));return{n:p for n,p in r.items()if n.startswith(f'{side:+}:')}
        banks={th:bw(th)for th in(-90.,6.25,10.,14.75)}
        opp=J.guard(a,o,c,m,d,(10.,10.));base=B0|{n:q for n,q in opp.items()if not n.startswith(f'{side:+}:')}
        s1=single(a,c,m,o,base,banks,fit,d,side)
        s2=keyed_fork(a,c,m,o,base,banks,fit,d,side)
        survive=[z for z in s1['candidates']if z['sample_rocker_hard_if_clear_at_10'] and
                 all(z['sample_rocker_hard_if_clear_at_10'][1:])]
        ks=[q for q in s2 if 'feed_and_reversal_both_axes'in q]
        reachable=[]
        if survive:
            for q in survive:
                u,v=q['axis_UV'];pid=q['part'];fa=q['sign_X_axis_to_W'];rot=c.F.rz(q['clock_deg'])@np.column_stack([fa*Z,X,fa*Y])
                H={'direct-pin':a.shape(m,pid,[u,v,12.],rot)}
                q['feed_and_reverse']=motion(a,c,o,H,base|banks[10.],fit|{'direct-pin':{mount(u,side)}})
        if ks:
            reachable=[q for q in ks if any(not v['number_hard_poses']for v in q['feed_and_reversal_both_axes'].values())]
        common[str(side)]=dict(
          direct_pin_count=len(s1['candidates']),direct_clear_at_10=sum(not v['first_nominal_10deg_hard']for v in s1['candidates']),
          direct_holds_both_ends=survive,direct_hold_in_existing_short_keeper=s1,
          grounded_two_key_count=len(s2),grounded_two_key_clear_at_10=sum(not v['first_10deg_hard']for v in s2),
          grounded_two_key_block_both_ends=ks,grounded_two_key_clear_path_screen=reachable,grounded_two_key_32056=s2)
    return common
def compact(rows,U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5):
    # Four signed frozen frames; report compact statistics plus actual first feed/withdrawal witnesses.
    for h,d in ((0.,20.),(13.25,32.)):
      F,K,Q,T,R,W,G,N,fit=J.build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
      G={k:p for k,p in G.items()if 'inner-guide'not in k}
      roof,rf=U.hood(a,o,m,d);fit|=rf
      keep=J.guard(a,o,c,m,d,(10.,10.))
      B0=R|G|N|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T,-.4*Y)|keep
      for side in (-1,1):
        record=rows[str(h)][str(side)]
        original=record['direct_hold_in_existing_short_keeper'].pop('candidates')
        stats={}; both_samples=[]; one_samples=[]; only_sign_sweep_evaluated=0
        intervals={-1:np.arange(9.75,6.249,-.25),1:np.arange(10.25,14.751,.25)}
        bh={th:{k:p for k,p in J.guard(a,o,c,m,d,(float(th),float(th))).items()if k.startswith(f'{side:+}:')}
             for angs in intervals.values() for th in angs}
        for q in original:
            k=','.join(map(str,q['axis_UV']))
            z=stats.setdefault(k,dict(candidates=0,clear=0,opening_side_6_25=0,more_closed_side_14_75=0))
            z['candidates']+=1
            v=q['sample_rocker_hard_if_clear_at_10']
            if v is not None:
                z['clear']+=1; z['opening_side_6_25']+=int(bool(v[1])); z['more_closed_side_14_75']+=int(bool(v[2]))
                u,v=q['axis_UV'];f=q['sign_X_axis_to_W'];rot=c.F.rz(q['clock_deg'])@np.column_stack([f*Z,X,f*Y])
                pin={'direct-pin':a.shape(m,q['part'],[u,v,12.],rot)}
                witness={}
                for direction,angs in intervals.items():
                    for th in angs:
                        hits=a.observe(c,pin,bh[th],{},limit=2)
                        if hits:witness[str(direction)]=dict(angle_deg=float(th),hard_hits=hits);break
                if len(witness)==2:both_samples.append(dict(geometry=q,first_signed_samples=witness))
                elif witness:one_samples.append(dict(geometry=q,first_signed_samples=witness))
                only_sign_sweep_evaluated+=1
        record['direct_hold_in_existing_short_keeper']['nominal_fixed_rows_summary']=stats
        record['direct_hold_in_existing_short_keeper']['sampled_functional_band_from10']=dict(
            scope='only keeper relative to nominal seated, 0.25 degree sampling; finite mesh sample not exact swept bound',
            approaches={str(k):[float(z[0]),float(z[-1]),len(z)]for k,z in intervals.items()},candidate_count=only_sign_sweep_evaluated,
            two_sign_count=len(both_samples),two_sign_witnesses=both_samples,one_sign_count=len(one_samples),
            one_sign_examples=one_samples[:2])
        # Compare near-phased coaxial candidate and unobstructing lower-cell candidate.
        ctr=[]
        for du,dv,pid in ((24.,40.,'43093'),(24.,48.,'43093')):
            q=next(q for q in original if q['axis_UV']==[side*du,d+dv]and q['part']==pid and q['clock_deg']==0.
              and q['sign_X_axis_to_W']==-1)
            k='direct-pin'; native=a.shape(m,pid,[side*du,d+dv,12.],np.column_stack([-Z,X,-Y]))
            f=fit|{k:{mount(du,side)}}
            q['bidirectional_W_feed_from_both_service_sides']=motion(a,c,o,{k:native},B0,f)
            ctr.append(q)
        record['direct_hold_in_existing_short_keeper']['two_43093_actual_feed_witnesses']=ctr
        original_32056=record.pop('grounded_two_key_32056')
        ex=sorted(original_32056,key=lambda q:(len(q['first_10deg_hard']),q['clip_origin_UVW']))
        record['sampled_grounded_two_key_32056_witnesses']=ex[:2]
    return rows
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    ap.add_argument('--base',type=Path);ap.add_argument('--stock',type=Path);ap.add_argument('--full',action='store_true')
    z=ap.parse_args();U=load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,A,P,S,o,Sh,a,s,c,m,H,R5=B.setup(z.root,z.base,z.stock)
    rows={str(h):one(U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    if not z.full:rows=compact(rows,U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5)
    print(json.dumps(dict(status='geometry spike; nominal 10-degree immobilization and installation distinct; no physical load or release permission',
      frozen_parent_manifest=PARENT,native_sources=H,per_height_and_side=rows,lower_rail_geometry_used=False,
      existing_key_24316_and_roof_kept=True,hardware_commands=0),sort_keys=True,indent=2))
if __name__=='__main__':main()
