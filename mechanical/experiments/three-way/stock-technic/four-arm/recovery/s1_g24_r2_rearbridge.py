"""RS1 independent rear 15L tie replaces original three coaxial station beams.

Remove both rear 6558s and their sockets: their shared row is now directly
anchored to existing W24 guides, W32 ties, W40 sides. Preserve the U−4
back bearing face and original two independent U12 travel stops.
The original front end-pin conflict remains unless tested separately.
"""
import argparse
import numpy as np
import s1_g24_r2 as G
from s1_g24_r2_contact import face
from s1_3749_32054_isolation import nearby,local
from r3_pin_local import section,radial,strict
from bare_s1_full import save_atomic
H=G.H
TAG='RS1-monolithic-32278-rear'

def geom(arm,s,phi):
    b,z=G.local_body(arm,s,phi,'inner-splice',s==16.)
    keys=('gear-positive-front-retaining-bearing','fixed-guide-0.0-','G24-rear-center-6536-round-spacer-','G24-rear-center-native-6558-through-')
    p=[];removed=[]
    for i,n,t in b+z:
        if i[2:].startswith(keys):removed.append((i,n,t))
        else:p.append((i,n,t))
    tie=(arm+'-'+TAG,'32278.dat',G.part(G.C,'32278',[0.,0.,0.],G.YOKE))
    return p,[tie],removed

def kind(x,y,arm):
    if x==arm+'-'+TAG:
        if y.startswith(arm+'-G24-guide-and-rear-tie-'):
            return 'existing U-hole W24 original two fixed guide supports'
        if y.startswith(arm+'-fixed-structural-tie-12L-'):
            return 'existing U-hole W32 of existing 3707 structural tie axis'
        if y.startswith(arm+'-common-centred-riser-pin-0-') and y.endswith('-0'):
            return 'existing true W40 U-round 2780 riser attachment'
        if y==arm+'-moving-8L-stop-spindle':
            return 'exact original central U-axis bearing fit at unchanged face'
    return None

def tip_contact(p,rs,arm,side):
    s=-1 if side=='N' else 1
    T=rs[0][2]
    k=next(t for i,n,t in p if i==arm+'-G24-3749-inner-key-'+side)
    plane=face(T,k,4.)
    d=[]
    for dx in(-.2,0.,.05,.1,.2,.4,.6,.8):
        # Artificial forced overshoot beyond blocked hard stop.
        K=k-[dx,0.,0.]
        y=strict(T,K)
        d.append(dict(overshoot_from_R2_nominal_retracted_datum_mm=dx,
                    strict_triangle_if_any=y,override_authorization=False))
    sg=s*16.
    beta=np.radians(np.arange(.5,360,.5))
    mx=radial(section(k,4.01,0.,sg),beta)[1]
    wall=radial(section(T,3.99,0.,sg),beta)[0]
    return dict(side=side,work_x_nominal_plane_U4_mm=plane,
       smallest_local_radial_void_allowance_mm=float(np.min(wall-mx)),
       directed_overshoot_diagnostic_only=d,
       new_gap_is_aperture_shape_not_greater_axial_travel_approved=True)

def change_contacts(old,base):
    # Compare actual optical outer wing supports being removed with their
    # surviving anchors; list any dock before deciding 64/72 unused.
    rows=[]
    for i,n,t in old:
        if 'fixed-guide-0.0' not in i:continue
        a=[u for u in nearby([(i,n,t)],base) if u['parts'][0]!=u['parts'][1]]
        rows.append(dict(removed=i,all_old_strict_intersections_new_base=a,
           strict_witness_W_abs_over_60=[q for q in a if abs(q['witness_UVW_mm'][2])>60.]))
    return rows

def test(arm,s,p):
    b,n,old=geom(arm,s,p)
    seen=nearby(n,b)
    good=[];bad=[]
    for x in seen:
        t=kind(*x['parts'],arm)
        (good if t else bad).append(dict(**x,typed=t))
    outer=local(G.C,[z for z in G.RAW if not z[0].startswith(arm+'-')]+G.TRAY,arm)
    result=dict(arm=arm,s=s,phi=p,structural_known=good,unmatched_internal=bad,external=nearby(n,outer))
    if s==0. and p==0.:
        result['known_unused_outer_wing_checks']=change_contacts(old,b+outer)
        result['pin_mouth_sections']=[tip_contact(b,n,arm,z) for z in 'NP']
    return result

def audit(out,base,arms):
    G.ready(base)
    report=dict(no_release=True,scope=__doc__,source=G.REF,results={})
    for arm in arms:
      data=[]
      for s,p in [(0.,0.),(0.,45.),(0.,-45.),(0.,90.),(0.,-90.),(8.,0.),(16.,0.),(16.,90.),(16.,-90.)]:
        q=test(arm,s,p);data.append(q);report['results'][arm]=data;save_atomic(out,report)
        print(arm,s,p,'unknown',[z['parts'] for z in q['unmatched_internal']], 'external',[z['parts'] for z in q['external']],flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=G.Path,default=G.BASE);p.add_argument('--arms',default='R')
    p.add_argument('-o','--output',type=G.Path,default=H/'s1-g24-r2-rear-independent-bridge.json')
    a=p.parse_args();audit(a.output,a.base,a.arms)

