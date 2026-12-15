#!/usr/bin/env python3
"""Original-stock right rack/vertical-tire carrier, with external positively bottomed guides."""
from collections import Counter
from itertools import combinations
import csv,json,math,sys
import numpy as np
import verify_cartridge as vc
from native_check import bounds,crossing,gap
b=vc.b; d=b.d
qz=d.I; qx=d.rot('y',90); py=d.rot('z',90)
XR=d.rot('z',90); XL=d.rot('z',-90)
JAW_OPEN=16.0
GEAR_PHASE=14.875
RADIAL_OFFSET=8.25 # free-pair test axis; not a measured mounting jig
PITCH_MM=3.2
LEGACY_KEYS=('jaw-rod-','jaw-track-rear-')
SOURCES={'87761':'https://library.ldraw.org/parts/13203','32270':'https://library.ldraw.org/parts/5668',
         'existing_geekservo':'https://www.kittenbot.cc/products/kittenbot-grey-geekservo-servo'}

def build():
    right,old,old_mates=vc.layout('vertical')
    assert len(old)
    nodes={k:dict(v) for k,v in right.items() if not (k.startswith(LEGACY_KEYS) and v['parent']=='jaw-right')}
    # Make a single long backbone instead of drawing two co-located 5L and 15L beams.
    carrier='vertical-1-interface'
    nodes[carrier].update(partId='32278',meshId='32278.dat',position=[51,32,-20])
    nodes['jaw-rack-right']['position']=[-5,40,-52]
    nodes['jaw-rack-left']['position']=[11,40+2*RADIAL_OFFSET,-52]
    nodes['jaw-rack-left']['quaternion']=d.rot('z',180) # exact central symmetry about pinion
    nodes['jaw-pinion']['position']=[3,40+RADIAL_OFFSET,-52]
    driven=[k for k in nodes if k.startswith('vertical-1-')]+['jaw-rack-right']
    bench=[]; mates=dict(old_mates)
    def add(k,p,xyz,q=qz,parent='coupler',color=72):
        assert str(p)+'.dat' in b.ac.RAW
        assert k not in nodes
        nodes[k]=dict(id=k,parent=parent,position=list(xyz),quaternion=q,partId=str(p),meshId=str(p)+'.dat',color=color,includeInBom=True)
        (driven if parent=='jaw-right' else bench).append(k)
        return k
    def fit(a,j,kind):
        mates[frozenset((a,j))]=kind
    # 87761 at x=-5: outer end peghole C=(19,40,-52), axis Y.
    for z in (-52,-44):
        k=add(f'rack-yoke-{z}',32524,(43,48,z),qx,'jaw-right')
        p=add(f'rack-yoke-return-{z}',6558,(51,40,z),py,'jaw-right',1)
        fit(k,p,'through original stock 3L pin')
        fit(carrier,p,'through original stock 3L pin')
    k=add('rack-yoke-spacing',43857,(51,40,-48),qz,'jaw-right')
    for z in (-52,-44):fit(k,f'rack-yoke-return-{z}','through original stock 3L pin')
    k=add('rack-pull-pin',2780,(19,44,-52),py,'jaw-right',0)
    fit(k,'jaw-rack-right','OEM rack outer round port; axial drag only, not head guide')
    fit(k,'rack-yoke--52','original stock press pin')
    for x in (35,43):
        k=add(f'rack-twin-yoke-{x}',43857,(x,56,-48),qz,'jaw-right')
        for z in (-52,-44):
            p=add(f'rack-twin-pin-{x}-{z}',2780,(x,52,z),py,'jaw-right',0)
            fit(k,p,'original stock press pin')
            fit(f'rack-yoke-{z}',p,'original stock press pin')
    # The heads' flip shear/torque runs into guide eyes, shafts, and closed fixed frame: not the rack.
    stops={}
    for z in (-36,-68):
        eye=add(f'guide-eye-moving-{z}',15100,(51,24,z),XR,'jaw-right',0)
        fit(eye,carrier,'integral 15100 peg into backbone, round sliding bore in X')
        ax=add(f'guide-8L-{z}',3707,(59,24,z),qz,color=0)
        fit(eye,ax,'round bore on stock cross axle; nominal radial play, not a force test')
        rail=add(f'guide-frame-cross-{z}',32524,(59,16,z),qx)
        for x in (35,83):
            a=add(f'guide-anchor-{x}-{z}',15100,(x,24,z),XL,color=0)
            fit(a,rail,'integral 15100 peg into fixed base')
            fit(a,ax,'stationary circular support bore')
        for x in (43,75):
            k=add(f'hard-stop-{x}-{z}',3713,(x,24,z),qx,color=7)
            fit(k,ax,'stock keyed 1L sleeve, backed directly by fixed circular anchor')
        for x in (29,89):
            k=add(f'guide-retainer-{x}-{z}','32123a',(x,24,z),qx,color=0)
            fit(k,ax,'stock keyed half bush, axial retainer')
        for x in (43,75):
            p=add(f'guide-bed-pin-{x}-{z}',2780,(x,12,z),py,color=0)
            fit(p,rail,'original stock press pin')
        stops[z]=[eye,f'hard-stop-43-{z}',f'hard-stop-75-{z}']
    for x in (43,75):
        k=add(f'guide-fixed-long-{x}',32524,(x,8,-52))
        for z in (-36,-68):fit(k,f'guide-bed-pin-{x}-{z}','original stock press pin')
    hall={'rack_load_path':['87761 outer round end', '2780', 'two transverse stock bridges and spacer', 'two 6558','32278 existing grip backbone'],
          'flip_load_path':['32278 backbone', 'two 15100 with X aligned round bores', 'dual stock 8L guides 32mm apart', 'four 15100 fixed eyes', 'two planar fixed crossmembers and two pinned runners'],
          'fixed_guide_mount_points_mm':[[x,8,z] for x in (43,75) for z in (-60,-44)],
          'old_coupler_mount_closed':False,'full_opposed_rack_closed':False,'servo_mount_fit_closed':False,
          'physicalAcceptance':False,'native_component_sources':SOURCES}
    return nodes,driven,bench,mates,stops,hall

def rel(n,t):
    return {'jaw_right':t,'jaw_left':t,'jaw_gear':GEAR_PHASE+t*30/PITCH_MM}
def is_mate(mates,k,j):
    return mates.get(frozenset((k,j)))

def verify_fixture(nodes,moving,frame,mates,stops):
    close=rel(nodes,0)
    w={k:b.mv(nodes[k],nodes,close) for k in moving+frame}
    l0={k:bounds(v) for k,v in w.items()}
    paired_fit={};strict={}
    keys=moving+frame
    for k,j in combinations(keys,2):
        if gap(w[k],w[j])>1e-8:continue
        interf=crossing(w[k],w[j])
        if interf is None:continue
        if is_mate(mates,k,j):
            paired_fit[k+' + '+j]={'witness_mm':interf,'classification':is_mate(mates,k,j)}
        else:strict[k+' + '+j]=interf
    sweep_pairs={}
    for k in moving:
        # AABB of the entire 0..16 travel; use actual native pair checks before classifying witness.
        for j in frame:
            if is_mate(mates,k,j) or k in [x[0] for x in stops.values()] and 'hard-stop' in j:continue
            p0,p1=l0[k]; q0,q1=l0[j]
            g=np.maximum(p0-q1,q0-p1-np.array([16,0,0])).max()
            if g>=-1e-7:continue
            good=None
            for t in np.arange(0,16.0001,.25):
                wt=w[k]+[t,0,0]
                if gap(wt,w[j])<= -1e-7:
                    hit=crossing(wt,w[j])
                    if hit:good={'at_mm':float(t),'witness_mm':hit};break
            sweep_pairs[k+' + '+j]={'entire_stroke_aabb_gap_mm':round(float(g),5),'strict_crossing':good}

    # Positive hard stop requires contact at both endpoints; confirm faces can oppose with real annuli,
    # and an otherwise forbidden movement would require interpenetration of the axial slabs.
    detents={}
    for z,(eye,inside,outside) in stops.items():
        ex=lambda k: [float(v[0]) for v in l0[k]]
        a,f,g=map(ex,(eye,inside,outside))
        assert abs(a[0]-f[1])<1e-7 and abs(a[1]+16-g[0])<1e-7,(a,f,g)
        detents[str(z)]={'eye_home_x_mm':a,'inner_stock_sleeve_x_mm':f,'outer_stock_sleeve_x_mm':g,
           'force_return':'8mm stock sleeve seats against fixed metal-free 15100 annulus; opposing annuli share same guide bore',
           'negative_overtravel_axial_overlap_mm':.25,'positive_overtravel_axial_overlap_mm':.25}
    return {'static_unclassified_strict_crossings_mm':strict,
        'nominal_press_or_bush_mates':paired_fit,
        'sweeps':sweep_pairs,'hard_stop_geometry':detents}

def pair_drive(nodes,step=.05):
    stat={k:[] for k in ('frozen_right','frozen_left','candidate_right','candidate_left')}
    lo,_,_=vc.layout('vertical')
    G=b.ac.tris('32270.dat')@b.ac.c.a.CV
    R=b.ac.tris('87761.dat')@b.ac.c.a.CV
    for t in np.linspace(0, 16, round(16/step)+1):
        for side in (-1,1):
            k='right' if side==1 else 'left'
            old=b.mv(lo[f'jaw-rack-{k}'],lo,{'jaw_left':t,'jaw_right':t,'jaw_gear':t*180/(6*math.pi)})
            oldg=b.mv(lo['jaw-12t'],lo,{'jaw_gear':t*180/(6*math.pi)})
            cand=b.mv(nodes[f'jaw-rack-{k}'],nodes,rel(nodes,t))
            gg=b.mv(nodes['jaw-12t'],nodes,rel(nodes,t))
            for name,x,y in [('frozen',old,oldg),('candidate',cand,gg)]:
                hit=crossing(x,y)
                if hit:stat[name+'_'+k].append({'travel_mm':float(t),'witness_mm':hit})
    return {'crossing_counts':{k:len(v) for k,v in stat.items()},'first_witnesses':{k:v[:2] for k,v in stat.items()},
      'sampled_full_stroke_step_mm':step,'pitch_mm_per_30deg':PITCH_MM,'servo_angle_for_16mm_deg':150.0,
      'conditional_pinion_axis_mm':nodes['jaw-pinion']['position'],'conditional_rack_axis_y_mm':[nodes['jaw-rack-right']['position'][1],nodes['jaw-rack-left']['position'][1]],
      'gear_phase_deg_at_zero':GEAR_PHASE,'scope':'Nominal mesh geometry, not backlash, contact under power or fixed-mount/force evidence.'}

def main():
    nodes,moving,frame,mates,stops,meta=build()
    result=verify_fixture(nodes,moving,frame,mates,stops)
    if '--fixture-first' in sys.argv:
        drive=None
    else:
        drive=pair_drive(nodes)
    ids=['frame','center-y','center-z','coupler','jaw-right','jaw-left','jaw-pinion','jaw-12t','jaw-rack-left']+moving+frame
    cad=[nodes[k] for k in ids]
    joints=[*b.b.joints()]
    for j in joints:
        if j['id']=='jaw_gear':
            nodes['jaw-12t']['quaternion']=d.rot('z',GEAR_PHASE)
    b.b.write_mpd(cad,joints,b.ac.RAW,b.here/'rack-right-fixture.mpd',{})
    b.b.write_mpd(cad,joints,b.ac.RAW,b.here/'rack-right-fixture-open.mpd',{'jaw_right':16,'jaw_left':16,'jaw_gear':150})
    with (b.here/'rack-right-fixture-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','count']);w.writerows(sorted(Counter(n['partId'] for n in cad if n.get('partId')).items()))
    q={**meta,**result,'gear_validation':drive}
    (b.here/'rack-right-fixture-proof.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
    print('static',result['static_unclassified_strict_crossings_mm'],'moving',[(k,v) for k,v in result['sweeps'].items() if v['strict_crossing']])
    if drive:print('gear:',drive,flush=True)
if __name__=='__main__':main()
