#!/usr/bin/env python3
"""Counterexample grid for geometric rack uplift; simulated case, not loaded clearing."""
from pathlib import Path
from functools import lru_cache
import json
import numpy as np
from native_check import crossing
import build_stock_rack_datum as datum

b,d=datum.b,datum.d
travel=np.linspace(0,12,121)

def scan():
    datum.fixture() # register original native assets
    G=b.ac.tris('32270.dat')@b.ac.c.a.CV
    R=b.ac.tris('87761.dat')@b.ac.c.a.CV
    baseR=[R,R@np.array(d.mat(d.rot('z',180))).T]
    pressure_offsets=(0,.025,.05,.075,.1,.125,.15,.2,.25,.3,.35,.4)
    phases=(-1.,-.5,0.,.5,1.)
    claims={}
    @lru_cache(None)
    def gear(phase,x):
        return G@np.array(d.mat(d.rot('z',13+phase+x*30/3.2))).T+[0,48,-52]
    for dy in pressure_offsets:
        for p in phases:
            results=[]
            for i,sign in enumerate((1,-1)):
                hits=[];witness=None
                for x in travel:
                    r=baseR[i]+[sign*(-5+x),48-sign*(8.4-dy),-52]
                    if (w:=crossing(r,gear(p,x))) is not None:
                        hits.append(round(float(x),6))
                        if witness is None:witness=w
                results.append({'first_travel_mm':hits[0] if hits else None,'count_121':len(hits),'witness_mm':witness})
            claims[f'{dy:.3f}/{p:+.1f}°']={'low':results[0],'high':results[1]}
        print('shift inward',dy,[(q,claims[f'{dy:.3f}/{q:+.1f}°']['low']['count_121'],claims[f'{dy:.3f}/{q:+.1f}°']['high']['count_121']) for q in phases],flush=True)
    return {'physicalAcceptance':False,'retentionGate':'unverified',
            'travel_mm':[0,12],'travel_sample_step_mm':.1,
            'measurement':'Each case shifts only the named rack toward the pinion relative to the seated 8.4mm datum. Counterexamples are exact intersections of native rigid meshes. Zero sample count is not a continuous fit, backlash, tooth-load or measured tolerance proof.',
            'nominal_inward_allowance_with_44mm_rail_mm':.4,'results':claims}

if __name__=='__main__':
    p=Path(__file__).with_name('rack-inward-float-proof.json')
    p.write_text(json.dumps(scan(),indent=2)+'\n')
