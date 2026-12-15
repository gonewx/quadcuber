"""Static stock rear splitter to two stock rods, with preserved old fixture and real OEM failures."""
import argparse,csv
from collections import Counter
from pathlib import Path
import numpy as np
import stock_split_outboard_corridor_r as A
from bare_s1_full import save_atomic
import s1_g24_r2_export as L
D=A.D;G=A.G;Q=A.Q;J=A.J;H=A.H;RD=A.RD
ROW=np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])

def layout(delta=0.,include_links=True):
    rows=[];mate=[]
    def add(i,n,p,r=D.I,c=71):
        rows.append(D.add(i,n,np.asarray(p)+[delta,0.,0.],r,c));return i
    def mates(i,*all):
        for y,kind in all:
            mate.append((i,y,kind))
    tongue=add('separate-5L-long-tongue','32316',[64.,8.,0.],D.LU,4)
    host={}
    for s in(-1,1):
        host[s]=add(f'rear-longitudinal-ball-host-32523-{s:+}','32523',[72.,16.*s,8.],D.LU,14)
    for u in (72.,80.):
        yy=add(f'two-station-thin-5L-11478-{u:g}','11478',[u,0.,14.],ROW,14)
        ss=add(f'actual-round-web-18654-{u:g}','18654',[u,8.,8.],D.LU,71)
        pp=add(f'actual-center-long-pin-6558-{u:g}','6558',[u,8.,8.],D.RW,8)
        mates(pp,(tongue,'actual U72 or U80 round hole in independent 5L tongue'),
              (yy,'original middle round hole in 11478, NOT either keyed end'),
              (ss,'native round through bore in 18654'))
        for s in(-1,1):
            x=add(f'actual-end-32062-{u:g}-{s:+}','32062',[u,16.*s,10.],D.RW,8)
            mates(x,(host[s],'actual U72 or U80 round bore in 32523 leg'),
                    (yy,'true end X-shaped hole in 11478; separate axle retention still unproven'))
    for s in (-1,1):
        if include_links:
            q,b,free=A.native_rows(delta,s)
            rows.extend([q,b,free])
        else:
            p0=A.geometry(delta,s)[0]
            b=A.F.stud(f'proposed-rear-ball-6628-{s:+g}',p0,1.);rows.append(b)
        mates(b['id'],(host[s],'actual nearest U64 round bore at V±16, not U64/V8 removable key'))
        if include_links:
            mates(q['id'],(b['id'],'normal modeled towball and socket at the rear, snap not quantified'),
                     (free['id'],'visual distal ball stud has no physical jaw seat or force path'))
    return rows,mate

def run(base,pub,out,net):
    Q.setup(base,pub);D.statrot.cache_clear();source=A.mesh(net)
    s,r,lk,old,_=RD.dock()
    kin=D.inpin()
    fork,_=RD.fork()
    all0,m=layout()
    expected={frozenset(q[:2]):q[2] for q in m}
    expected[frozenset([lk['id'],'separate-5L-long-tongue'])]='unchanged original through-hole at U56'
    expected[frozenset([kin['id'],'separate-5L-long-tongue'])]='unchanged original separate round release socket at U64/V8'
    contacts=D.near(all0,s+r+[lk,kin]+all0+fork)
    hard=[q for q in contacts if frozenset(q['ids']) not in expected]
    yid={q['id']:q for q in all0}
    poses=[]
    for side in(-1,1):
        for u,v,w in ((64.,16.*side,8.),(72.,16.*side,8.),(80.,16.*side,8.)):
            id=f'rear-longitudinal-ball-host-32523-{side:+}'
            poses.append(dict(genuine=id,center_UVW_mm=[u,v,w],
               aperture_radii_mm=D.zone(id,yid[id]['triangles_mm'],2,np.array([u,v,w]))))
    state=dict(scope=__doc__,status='HOLD',official=source,
        rear_splitter_introduces_no_members_in_U56_lock_or_U64_V8_input_holes=True,
        original_tongue_replaced_only_for_separate_static_fixture_not_a_drop_in_upgrade=True,
        no_distal_clamp_pivot_no_real_two_sided_rotor_reaction_no_power=True,
        supported_paths_two_distinct_U72_U80_x_post_joint_centers=True,
        no_axial_end_retention_guarantee_for_four_keyed_32062=True,
        actual_part_name_position_mm={p['id']:dict(native_id=p['part_id'],origin_UVW_mm=p['origin_mm'].tolist())for p in all0},
        actual_bore_on_both_load_paths=poses,
        unmatched_strict_nominal_hard=hard,
        named_stock_fit_strict_surfaces=[dict(q,purpose=expected[frozenset(q['ids'])])for q in contacts if frozenset(q['ids'])in expected])
    save_atomic(out,state)
    no_unmounted=[x for x in all0 if not x['id'].startswith('proposed-jaw-ball-6628')]
    # Preserved original radial fork, physically checked against all proposed new
    # local objects. Its old continuous path was validated against the old chassis
    # only. U64 pin truly absent for this check, the U56 lock remains installed.
    state['do_not_transfer_previous_fork_path_without_rescanning_new_parts']=D.exact_along(
         fork,no_unmounted,1,-1.,64.,[])
    q=next(x for x in fork if x['id']=='fork-spacing-tube-Vneg8')
    j=next(x for x in all0 if x['id']=='new-stock-2739a-corridor--1')
    gg=next(x for x in r if x['id']=='rotor-guide-39793')
    state['near_first_true_fork_collision_strict_bracket_to_render']=[
       dict(radial_retreat_mm=x,moving=q['id'],stationary=j['id'],
            strict=D.strict(D.pose(q,[0.,-x,0.])['triangles_mm'],j['triangles_mm']))
       for x in(.07,.071,.073,.075)]
    state['separate_long_tongue_hit_old_39793_with_key_and_lock_removed_for_probe_only']=[
       dict(outward_U_mm=x,moving=all0[0]['id'],stationary=gg['id'],
            strict=D.strict(D.pose(all0[0],[x,0.,0.])['triangles_mm'],gg['triangles_mm']))
       for x in(.39,.4,.41,.45)]
    save_atomic(out,state)
    print('static unmatched',len(hard),[(q['ids'],q['witness_world_mm'])for q in hard])
    print('original fork now',state['do_not_transfer_previous_fork_path_without_rescanning_new_parts']['exact_surface_encounters_including_touch'][:4])
    return state

def export(out,bom,base,pub,net):
    Q.setup(base,pub);D.statrot.cache_clear();A.mesh(net)
    s,r,lock,old,_=RD.dock();fork,_=RD.fork();rows,_=layout()
    def retreat(x):return [D.pose(q,[0.,-x,0.])for q in fork]
    frames=[
      ('01-static-rear-with-both-native-ties',s+r+[lock,D.inpin()]+rows+fork,
       'Static nominal rear only; distal studs have no seated jaw support. Fork, key and lock remain original.'),
      ('02-before-first-touch-0p070',s+r+[lock]+rows+retreat(.07),
       'Original U64 input key removed; −V0.070 millimetre only, before the new first encounter.'),
      ('03-native-hard-hit-0p073',s+r+[lock]+rows+retreat(.073),
       'REJECTED: old fork tube penetrates the negative side native 2739a after the 0.071021mm boundary.'),
      ('04-separate-tongue-about-to-hit-old-guide',s+r+[D.pose(rows[0],[.39,0.,0.])],
       'ISOLATED diagnostic before +0.400mm axial encounter; U56 and U64 pins deliberately absent for this probe.'),
      ('05-separate-tongue-hard-hit-old-guide',s+r+[D.pose(rows[0],[.41,0.,0.])],
       'REJECTED isolated diagnostic: long 32316 tongue penetrates preserved 39793 guide, not a valid mechanism pose.')]
    raw=[];native={};needs=set();counts={}
    for title,scene,note in frames:
        raw+=['0 FILE outboard-r-'+title+'.ldr','0 Single R OEM geometric study only.',f'0 {note}']
        assert len({q['id']for q in scene})==len(scene)
        for q in scene:
            R=q['rotation'];p=q['origin_mm'];n=q['part_id']
            assert np.max(np.abs(G.C.mesh(n)*.4@R.T+p-q['triangles_mm']))<1.e-7
            raw+=['0 '+q['id'],L.emit(n,p,R,q['color'])];needs.add(n)
        counts[title]=Counter((q['part_id'],q['color'])for q in scene)
    def load(n):
        n=G.C.resolve(n)
        if n in native:return
        ns=G.C.files[n];native[n]=ns
        for l in ns:
            x=l.split()
            if x and x[0]=='1':load(' '.join(x[14:]))
    for n in sorted(needs):load(n)
    for n,ls in native.items():raw+=['0 FILE '+n,*ls]
    out.write_text(chr(10).join(raw)+chr(10))
    with bom.open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['frame','part','display_color','qty'])
        for n,parts in counts.items():
            for (p,c),qty in sorted(parts.items()):w.writerow([n,p,c,qty])
    print('native replay',[(k,sum(v.values()))for k,v in counts.items()],len(native))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('--get-official',action='store_true')
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-outboard-yoke-r.json')
    p.add_argument('--export-only',action='store_true')
    p.add_argument('--export',action='store_true')
    a=p.parse_args()
    if not a.export_only:run(a.base,a.published_b5,a.output,a.get_official)
    if a.export or a.export_only:export(a.output.with_suffix('.mpd'),a.output.with_name(a.output.stem+'-bom.csv'),a.base,a.published_b5,a.get_official)
