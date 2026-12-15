#!/usr/bin/env python3
"""Recheck the two paired original stack interfaces, not just any fastener."""
import argparse, importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
L=importlib.util.spec_from_file_location('native_axis',H/'five-x-heel-axis-check.py')
a=importlib.util.module_from_spec(L);L.loader.exec_module(a)
p=argparse.ArgumentParser();p.add_argument('unbanded',type=Path);p.add_argument('new',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-heel-centre-spine-pins.json');s=p.parse_args()
o,n=[a.load(f) for f in [s.unbanded,s.new]]
report=[]
for arm,sgn in [('x-p',1),('x-n',-1)]:
    beam=n[arm+'-shared-shallow-square-capture-spine']
    assert beam['part']=='32523.dat'
    C=beam['center']
    lane=[sgn*(x[0]-C[0]) for x in (n[arm+'-shared-shallow-square-stack-pin-48']['center'],n[arm+'-shared-shallow-square-stack-pin-56']['center'])]
    assert np.allclose(lane,[0,8])
    for k,owner in [(48,'cup-core'),(56,'turntable-ring')]:
        before=o[arm+'-couple-torque-pin-1-'+str(k)]
        after=n[arm+'-shared-shallow-square-stack-pin-'+str(k)]
        existing=n[arm+'-'+owner]
        assert np.allclose(before['bbox'][1],after['bbox'][1])
        assert np.allclose(before['bbox'][0][[0,2]],after['bbox'][0][[0,2]])
        assert np.isclose(before['bbox'][0][1]-after['bbox'][0][1],8)
        inherited=a.a.g.collides(before,existing); extended=a.a.g.collides(after,existing)
        through_new=a.a.g.collides(after,beam)
        assert inherited and extended and through_new
        report.append({'arm':arm,'same_axis_id':k,'extended_8mm_only_at_lower_end':True,
                       'old_bounds_mm':before['bbox'].round(7).tolist(),'new_bounds_mm':after['bbox'].round(7).tolist(),
                       'prior_native_stock_hole_interface':inherited,'new_native_stock_hole_interface':extended,
                       'added_three_layer_witness':through_new})
s.output.write_text(json.dumps({'scope':'Proven matching native axes and extension direction, not mechanical insertion or force', 'stacks':report,
                                 'commands':0,'release':False},indent=2)+'\n')
