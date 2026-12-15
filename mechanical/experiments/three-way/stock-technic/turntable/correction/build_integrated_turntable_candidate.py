#!/usr/bin/env python3
"""Assemble the verified stock submodules into one native, explicitly un-released mechanical candidate."""
from collections import Counter
from itertools import combinations
import csv,json
import numpy as np
from native_check import bounds,crossing,gap
import build_dual_APQ_opposed_12 as dual
import build_rocker_EV3_mount as rocker
import build_geekservo_drive_coupon as servo
b=dual.b

def lay():
    orig,base,_=b.layout()
    nd,*_=dual.build()
    rocker_nd,_,rr,_=rocker.build()
    _,ge=servo.build()
    drop=[]
    for k,n in list(base.items()):
        if 'partId' not in n:continue
        skip=(n.get('optional',False) or n['id'].startswith(('touch-','coupler-','carrier-','input-pin-','input-bush-',
              'input-link-','follower-link-','follower-pin-','follower-bush-')) or n['parent'] in ('jaw-left','jaw-right')
              or k in ('jaw-12t','jaw-servo'))
        if skip:drop.append(k);del base[k]
    # Replace the two previous Z=-48 braces obstructing the keyed input with actual adjacent-plane
    # station braces at Z=-72, the end column of both 7x5 rear frames. No old stiffness member is just deleted.
    towers=[]
    q=rocker.normal_X_vertical
    for si in (-1,1):
        for v in [f'outer-y-brace-{56*si}--48',*(f'tower-side-pin-{56*si}-{y}--48' for y in (-56,-32,-16))]:
            if v in base:del base[v];drop.append(v)
        k=f'fixed-tower-step-{si}'
        base[k]=dict(id=k,parent='frame',partId='40490',meshId='40490.dat',position=[64*si,-40,-72],quaternion=q,color=72,includeInBom=True)
        towers.append(k)
        for y in (-56,-40,-24,-8):
            k=f'fixed-tower-step-pin-{si}-{y}'
            base[k]=dict(id=k,parent='frame',partId='2780',meshId='2780.dat',position=[60*si,y,-72],quaternion=b.d.I,color=0,includeInBom=True)
            towers.append(k)
    # Same-plane legacy rails had 15.2 mm of coincident ABS. Stagger and bridge using real stock.
    bed=[]
    def stock(k,pid,xyz,q=b.d.I,color=72):
        base[k]=dict(id=k,parent='frame',partId=str(pid),meshId=str(pid)+'.dat',position=list(xyz),quaternion=q,color=color,includeInBom=True)
        bed.append(k)
    qx=b.d.rot('y',90); py=b.d.rot('z',90); ay=b.d.rot('x',90)
    for k,n in list(base.items()):
        if k.startswith('foundation-'):
            if n['position'][2]==-88:n.update(position=[*n['position'][:2],-96],partId='32525',meshId='32525.dat')
            elif n['position'][2]==16:n.update(position=[*n['position'][:2],8])
        if k.startswith('cross-bed-') and n['position'][2] in (-120,-48):
            x,y,z=n['position']
            yy,zz=((-64,-128) if y==-64 else (-80,-120)) if z==-120 else ((-80,-64) if y==-64 else (-80,-48))
            n['position']=[48 if x>0 else -48,yy,zz]
            bed.append(k)
        if k.startswith('cross-pin-') and n['position'][2] in (-120,-48):
            del base[k];drop.append(k)
    for y,z in ((-56,-128),(-88,-120),(-88,-64),(-88,-48)):
        stock(f'bed-new-cross-lap-{y}-{z}',32316,(0,y,z),qx)
        for x in (-16,-8,8,16):
            stock(f'bed-new-cross-lap-pin-{x}-{y}-{z}',2780,(x,y-4 if y==-56 else y+4,z),py,0)
    for x in (-72,72):
        stock(f'bed-side-bridge-{x}',32316,(x,-64,-48))
        for y,z in ((-68,-128),(-76,-120),(-68,-56)):
            stock(f'bed-upper-mount-pin-{x}-{z}',2780,(x,y,z),py,0)
        stock(f'bed-four-layer-spacer-{x}',43857,(x,-80,-36))
        for z in (-64,-48,-40):
            stock(f'bed-four-layer-axle-{x}-{z}',32073,(x,-76,z),py,0)
            for y in (-94,-58):stock(f'bed-four-layer-cap-{x}-{y}-{z}','32123a',(x,y,z),ay,0)
    # Explicit replacement by actual native structure; no schematic old jaw/servo/coupler solids in this assembly.
    base.update(nd)
    for x in rr:base[x]=rocker_nd[x]
    for x,n in ge.items():base[x]=n
    meta={'named_new_native_assemblies':{'opposed_12mm_and_APQ':sorted(k for k,n in nd.items() if n.get('partId')),
      'rocker_EV3_mount':rr,'OEM_servo_stock_joiner_only':sorted(ge),'clear_replacement_tower_braces':towers,'restored_real_foundation_joint':bed},'frozen_removed_instances':drop,
      'unmodelled':['Actual installed OEM grey servo enclosure and load-bearing case mount','external stock safety keeper and wired sensing',
        'loaded three-actuator torque, gear flank fit/temperature, rubber grip and independent retaining force',
        'original parts outside independently resolved and validated pair sets'],
      'physicalAcceptance':False,'wholeMachineAcceptance':False,'measuredActuatorTorque':False,
      'nominal_CAD_dimensions_mm':{'gear_pitch_right_travel':12,'cube_side':56,'gear_backlash_profile':'candidate ±8.4 seated'},
      'nominal_axle_datum_old_fourbar':True}
    return base,drop,meta

def check(base):
    identities=[k for k,n in base.items() if n.get('meshId')]
    patched=[k for k in identities if k.startswith(('left_APQ:','adaptor-','guide-','left:guide-','rocker-','OEM-','pinion-front-',
             'pinion-rear-','fixed-datum-','fixed-3191-L-','fixed-tower-step-','A-keyed-','input-link-','bed-','foundation-','cross-bed-'))]
    # Narrow candidate diagnostic, localized to the mixed assembly HOME; do not test unrelated
    # preserved gear/shaft mating surfaces and do not waive any unknown new penetrations.
    pose={'jaw_left':0,'jaw_right':0,'jaw_gear':0}
    native={k:b.mv(base[k],base,pose) for k in identities}
    lim={k:bounds(v) for k,v in native.items()}
    looked=set();witness={}
    for i in patched:
        for j in native:
            if i==j or frozenset((i,j)) in looked:continue
            looked.add(frozenset((i,j)))
            # Fixed fastener contact shown independently in submodule proofs; include only nonfastener body checks here.
            if base[i]['partId'] in ('2780','6558','15100','32123a','3713','44294','32073','3707','50450','43093') or base[j]['partId'] in ('2780','6558','15100','32123a','3713','44294','32073','3707','50450','43093'):
                continue
            ai,bi=lim[i];aj,bj=lim[j]
            if np.maximum(ai-bj,aj-bi).max()>=-1e-7:continue
            p=crossing(native[i],native[j])
            if p is not None:witness[i+' + '+j]=p
    return {'scope':'HOME diagnostic only; checks new hard bodies, excludes all pins/shafts/bushes and control feedback. Not a whole-build release.',
            'strict_mixed_hard_body_crossings':witness,'tested_geometric_scope':len(looked)}

def main():
    base,drop,meta=lay()
    todo=set(base)
    ordered=[]
    def visit(k):
        if k not in todo:return
        p=base[k]['parent']
        if p:visit(p)
        todo.remove(k);ordered.append(base[k])
    for k in sorted(base):visit(k)
    b.b.write_mpd(ordered,b.b.joints(),b.ac.RAW,b.here/'turntable-stock-integrated-study.mpd',{})
    P=Counter((n['partId'],n['color']) for n in ordered if n.get('partId'))
    with (b.here/'turntable-stock-integrated-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['stock_part_id','ldraw_color','count']);w.writerows([*k,v] for k,v in sorted(P.items()))
    out={**meta,'native_instances':sum(P.values()),'home_screen':check(base)}
    (b.here/'turntable-stock-integrated-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print('Instances',out['native_instances'],'diagnostic',out['home_screen'])
if __name__=='__main__':main()
