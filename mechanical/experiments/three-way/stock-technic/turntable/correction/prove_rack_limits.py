#!/usr/bin/env python3
"""Tooth-end, phase sensitivity, and independent stop inequalities for the right fixture."""
from pathlib import Path
import json
import numpy as np
import build_rack_fixture as f
from native_check import crossing,bounds

def main():
    b=f.b; nd,moving,bench,_,stops,_=f.build()
    R=b.ac.tris('87761.dat')@b.ac.c.a.CV
    G=b.ac.tris('32270.dat')@b.ac.c.a.CV
    def pair(gap,extra,t,uncentered=False):
        h=G@np.array(b.d.mat(b.d.rot('z',f.GEAR_PHASE+extra+t*30/f.PITCH_MM))).T
        return crossing(h,R+[(3 if uncentered else -8)+t,-gap,0])
    tests={}
    for y in (8,8.225,8.25,8.3,8.4,8.5):
        row={}
        for e in (-1.,-.5,0.,.5,1.):
            hit=[]
            for m in np.linspace(0,16,81):
                w=pair(y,e,m)
                if w:hit.append({'travel_mm':m,'relative_witness_mm':w})
            row[str(e)]={'samples':81,'strict_crossings':len(hit),'first_mm':hit[0] if hit else None}
        tests[str(y)]=row
    phase_window={}
    for y in (8.25,8.4,8.5):
        x={}
        for t in (0.,4.,8.,12.,16.):
            first={}
            for sign in (-1,1):
                for d in np.arange(.125,8.125,.125):
                    if pair(y,sign*d,t):
                        first['negative' if sign<0 else 'positive']=d
                        break
            x[str(t)]=first
        phase_window[str(y)]=x
    all_stops={}
    for z,(eye,inside,outside) in stops.items():
        lo,hi=bounds(b.mv(nd[eye],nd))
        _,inner_hi=bounds(b.mv(nd[inside],nd))
        outer_lo,_=bounds(b.mv(nd[outside],nd))
        gauge=lambda t:(lo[0]+t-inner_hi[0],outer_lo[0]-(hi[0]+t))
        h={str(q):[round(float(a),5) for a in gauge(q)] for q in (-.25,0,.25,8,15.75,16,16.25)}
        assert h['-0.25'][0]==-.25 and h['16.25'][1]==-.25,h
        assert h['0'][0]==0 and h['16'][1]==0,h
        all_stops[str(z)]={'normal_gap_mm_inner_outer':h,'gear_phase_dependency':None,
                'positive_annulus_reaction_order':['15100 moving eye','3713 solid stock sleeve','15100 stationary eye shoulder','fixed crossmembers','four crossmember/runners press pins']}
    result={'gear_axes_mm':nd['jaw-pinion']['position'],'rack_home_centres_mm':[nd['jaw-rack-right']['position'],nd['jaw-rack-left']['position']],
       'gear_travel_deg':150,'native_tooth_crest_span_mm':[-11.6,11.6],
       'pinion_centre_relative_rack_at_0_and_16_mm':[8,-8],
       'tolerance_sweep_81_samples_per_cell':tests,
       'first_elastic_or_hard_tooth_contact_approx_by_0p125_deg_phase_perturbation':phase_window,
       'phase_scan_caution':'At material rest without tooth force, an angular perturbation can reveal nominal flank contact; this is not measured gear lash, elastic force or a permitted physical stall.',
       'hard_stops':all_stops,'motor_not_used_as_limit':True,
       'powered_stop_stall_not_allowed':True,'physicalAcceptance':False}
    p=b.here/'rack-stop-phase-proof.json'
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('nominal ±8.25 phase cases',[(k,v['strict_crossings']) for k,v in tests['8.25'].items()])
    print('alternative ±8.5 phase cases',[(k,v['strict_crossings']) for k,v in tests['8.5'].items()])
    print('stops',all_stops)
if __name__=='__main__':main()
