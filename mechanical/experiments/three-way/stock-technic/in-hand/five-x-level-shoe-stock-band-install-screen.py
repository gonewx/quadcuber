#!/usr/bin/env python3
"""Nominal over-the-flange and free-length gauge; not material proof."""
import argparse,importlib.util,json,math,subprocess
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('stand_belt',H/'five-x-stand-belt-witness.py')
b=importlib.util.module_from_spec(S);S.loader.exec_module(b)
def run(root,report):
    native=json.loads(subprocess.check_output(['node',str(H/'five-x-stand-belt-witness.cjs'),str(root)]))
    d={o['id']:np.asarray(o['verts']).reshape(-1,3) for o in native['objects'] if o['id'].endswith('.dat')}
    flanges={i:float(np.linalg.norm(d[i][:,:2],axis=1).max()) for i in ('3713.dat','42610.dat')}
    assert np.isclose(flanges['3713.dat'],3.6,atol=.008) and np.isclose(flanges['42610.dat'],5.6,atol=.008),flanges
    rr=.8;free=math.pi*15; rows=[]
    for state in report['samples']:
        P=state['same_shell_two_pulley_samples']['x-p']
        fixed=P['fixed_bore_mm'][1:];moving=P['moving_bore_mm'][1:]
        flange_length=b.loop(flanges['3713.dat']+rr,flanges['42610.dat']+rr,fixed,moving)
        rows.append({'platform_y_mm':state['dy_mm'],'installed_geometric_centerline_mm':P['model_length_mm'],
        'upper_free_circumference_mm_for_positive_geometric_excess':P['model_length_mm'],
        'upper_equivalent_free_diameter_mm_for_positive_geometric_excess':round(P['model_length_mm']/math.pi,7),
        'minimum_model_circle_path_over_both_flanges_at_once_mm':round(flange_length,7),
        'both_flange_model_extra_length_vs_free_15mm_mm':round(flange_length-free,7),
        'both_flange_model_strain_proxy_no_rubber_law_pct':round(100*(flange_length/free-1),6)})
    return {'status':'DO_NOT_FORCE_OR_ENERGIZE','original_belt_free_centerline_mm':free,
       'native_flange_outside_radius_mm':flanges,'nominal_free_inner_radius_mm':7.5-rr,
       'records':rows,
       'limited_comparison':'Same-plane simultaneous-over-both-flanges path only. An off-plane or single-flange sequence might use less stretch and needs actual assembly evidence. Not a minimum of all installation approaches.',
       'actual_band_measured':False,'rubber_stress_or_force':None,'real_assembly_pass':None,
       'physical_advisory':'Keep fixed caps engaged and mechanically lock both cups first. Do not force the band over both flanges or make a notched/damaged strap fit. Compare the actual free loop and measure retained support using the three force paths.',
       'layer_commits':0}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=H.parents[4]);p.add_argument('--report',type=Path,default=H/'five-x-level-shoe-stock-band-x96-tube.json');p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-band-x96-install.json');A=p.parse_args()
    d=run(A.root,json.loads(A.report.read_text()));A.output.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    for r in d['records']:print(r)
