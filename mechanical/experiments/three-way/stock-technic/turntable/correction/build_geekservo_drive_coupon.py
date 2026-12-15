#!/usr/bin/env python3
"""Current factory 9g male-cross datum, standard joiner and two bearing planes; not an OEM STEP or force proof."""
from collections import Counter
from itertools import combinations
import csv,json,math
import numpy as np
from native_check import crossing,bounds,gap
import build_opposed_12_fixture as op
b=op.b;d=b.d

def build():
    s,m=op.build()
    add={}
    q=[.5,.5,.5,.5]
    def A(k,p,P,rot=d.I,col=72):
        add[k]=dict(id=k,partId=str(p),meshId=str(p)+'.dat',position=list(P),quaternion=rot,parent='coupler',color=col,includeInBom=True)
        assert add[k]['meshId'] in b.ac.RAW
        return k
    A('OEM-2L-stock-joiner',59443,(0,48,-84),d.rot('z',13),0)
    A('OEM-7L-pinion-axle',44294,(0,48,-55.6),b.b.qmul(d.rot('z',13),d.rot('y',90)),0)
    A('pinion-rear-bearing',32524,(0,48,-68),q)
    A('pinion-front-bearing',32316,(0,48,-36),q)
    A('pinion-bearing-retainer','32123a',(0,48,-30),d.rot('z',13),0)
    for x in (-24,24):
        A(f'pinion-rear-rack-chassis-pin-{x}',2780,(x,48,-64),d.rot('y',90),0)
    for x in (-16,16):
        rr=d.rot('x',90)
        if x<0:rr=b.b.qmul(d.rot('y',180),rr)
        A(f'pinion-front-angled-riser-{x}',32526,(x,48,-28),rr)
        A(f'pinion-front-riser-pin-{x}',2780,(x,48,-32),d.rot('y',90),0)
    return s,add

def main():
    s,addon=build();alln={**s,**addon}
    pp={k:b.mv(alln[k],alln) for k in list(addon)+[x for x,n in s.items() if n.get('meshId')]}
    m={}
    def allow(k,j):
        return ('OEM-7L-pinion-axle' in (k,j) and (j if k=='OEM-7L-pinion-axle' else k) in ('jaw-12t','OEM-2L-stock-joiner','pinion-rear-bearing','pinion-front-bearing','pinion-bearing-retainer')) or (
            'pinion-rear-rack-chassis-pin' in (k+' '+j) and ('rear-bearing' in (k+' '+j) or 'fixed-3191' in (k+' '+j))) or (
            'pinion-front-riser-pin' in (k+' '+j) and ('front-bearing' in (k+' '+j) or 'front-angled-riser' in (k+' '+j)))
    hits={};joints={}
    for k in addon:
        for j in pp:
            index=frozenset((k,j))
            if k==j or index in m:continue
            m[index]=True
            # Sweep clamping displacement, unlike holding the mocked mechanism at a single pose.
            for shift in (0,.25,.5,1,2,4,6,8,10,12) if alln[j]['parent'] in ('jaw-right','jaw-left') else [0]:
                A,B=pp[k],pp[j]
                if shift:B=B+[shift*(-1 if alln[j]['parent']=='jaw-left' else 1),0,0]
                if gap(A,B)>=-1e-7:continue
                w=crossing(A,B)
                if w is None:continue
                r={'jaw_mm':shift,'witness_mm':w}
                (joints if allow(k,j) else hits)[k+' + '+j]=r
                break
    docking={
       'datasheet_name':'GeeKservo DongGuan JiBei DP3009-01 JM9G',
       'datasheet_source':'https://nettigo.eu/attachments/589',
       'supplier_variant_must_be_matched':True,
       'catalog_voltage_V_operating_for_DP3009_01':[4.8,6.0],
       'shaft_Cross_nominal_male_length_mm':5.6,'source_shaft_bearing_RP2040_position_current_feedback':False,
       'source_own_boundaries_and_overcurrent_timer':False,
       'drawing_case_profile_max_length_width_mm':[40,16],
       'drawing_side_hole_spacing_mm':[32,8],
       'shaft_to_right_mounting_column_mm':12,
       'case_assumed_shoulder_plane_Z':-92,
       'male_nominal_exposed_Z_span':[-92,-86.4],
       'OEM_body_bounding_mm_unmodelled_pins_and_wires':[[-24,40,-120.8],[16,56,-92]],
       'joiner_Z_span_mm':[round(c[2],5) for c in bounds(pp['OEM-2L-stock-joiner'])],
       'shaft_Z_span_mm':[round(c[2],5) for c in bounds(pp['OEM-7L-pinion-axle'])],
       'available_effective_nominal_joiner_engagement_male_mm':5.6,
       'available_effective_nominal_joiner_engagement_axle_mm':7.6,
       'bearing_planes_Z_mm':[-68,-36],
       'requested_12mm_output_turn_deg':112.5,
       'gear_phase_sensor_still_required':True,
       'scope':'Source outer-case and male shaft-axis envelope from the drawing only. Do not fabricate the manufacturer shaft mesh. Cross bore joiner bore and native stocked part units are modeled. The OEM case mounting pins, precise pin shoulder engagement, independent front riser top attachment, cables, loaded centering and forces are unverified.'}
    result={**docking,'strict_nonmating_local_crossings_mm':hits,'strict_expected_AX_mates':joints,'physicalAcceptance':False}
    # A small CAD includes just the true stocked coupling, bearings and datum support, no invented servo body.
    N=[s[k] for k in ('frame','center-y','center-z','coupler','jaw-pinion','jaw-12t')
       +tuple(k for k in s if 'fixed-3191' in k or 'outward-datum' in k)]
    N+=list(addon.values())
    b.b.write_mpd(N,b.b.joints(),b.ac.RAW,b.here/'geekservo-male-datum-coupling.mpd',{})
    with (b.here/'geekservo-male-datum-coupling-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','quantity']);w.writerows(sorted(Counter(n['partId'] for n in N if n.get('partId')).items()))
    (b.here/'geekservo-male-datum-proof.json').write_text(json.dumps(result,indent=2)+'\n')
    print('unplanned',hits,'shaft',docking['shaft_Z_span_mm'],'joiner',docking['joiner_Z_span_mm'],flush=True)
if __name__=='__main__':main()
