#!/usr/bin/env python3
"""Only classify explicitly named native stack interfaces in the compact palm candidate."""
import argparse,json
from pathlib import Path
H=Path(__file__).resolve().parent
def pairtype(w):
    n,o=sorted([w['a'],w['b']])
    if n[:3]!=o[:3]:return None
    arm=n[:3];near=-1 if arm=='x-n' else 1
    n=n.removeprefix(arm+'-');o=o.removeprefix(arm+'-')
    if not(n.startswith('level-') and o.startswith('level-')):
        if o.startswith('level-'):n,o=o,n
        n=n.removeprefix('level-')
        old={
          'shell-positive-shelf-index':{f'shell-corner-1-1',f'shelf-ax{near}'},
          'stock-shelf-second-key':{f'shelf-ax{near}'},
          'stock-shelf-outer-collar':{f'shelf-ax{near}'},
          'shell-drilled-stock-link':{f'shelf-angle-pin{near}'},
          'upper-stop-same-hole-longpin-48':{'cup-core','couple-torque-link-1'},
          'upper-stop-same-hole-longpin-56':{'turntable-ring','couple-torque-link-1'},
        }
        return 'explicit native old-shell stock fit' if o in old.get(n,set()) else None
    n=n.removeprefix('level-');o=o.removeprefix('level-')
    N={n,o}
    if ('moving-one-stock-three-eye-pin' in N and any(k in N for k in ['moving-shared-double-pad-key','real-flat-shoe--1','real-flat-shoe-1'])):
        return 'one stock native common-shoe pin'
    for y in (-40,-48):
        if 'moving-crossshaft-'+str(y) in N:
            k=next(x for x in N if x!='moving-crossshaft-'+str(y))
            if k in ('moving-keyed-upright-40','moving-keyed-upright-80','rod-3L-'+str(y)) or k.startswith(('moving-spacer-'+str(y)+'-','moving-collar-'+str(y)+'-')) or (y==-40 and k in ('moving-shared-double-pad-key','one-stock-upper-compression-shoulder')):
                return 'moving rod exact X-shaft/bore stack'
        if 'fixed-eye-pin-'+str(y) in N:
            k=next(x for x in N if x!='fixed-eye-pin-'+str(y))
            if k in ('fix-keyed-32140-tower','rod-3L-'+str(y)) or k.startswith(('fixed-rod-keeper-'+str(y),'fixed-rod-spacer-'+str(y))):
                return 'fixed rod exact X-shaft/bore stack'
    if 'single-fixed-crossshaft' in N:
        k=next(x for x in N if x!='single-fixed-crossshaft')
        if k in ('rod-3L--40','fix-keyed-32140-tower','perpendicular-anchor-key-40','perpendicular-anchor-key-56','one-stock-lower-compression-stop') or k.startswith('single-fixed-crossshaft-collar-'):
            return 'two keyed old-shell braces and shaft A'
    if ('one-stock-upper-compression-stop' in N and any(x.startswith('upper-stop-same-hole-longpin-') for x in N)):
        return 'upper stock stop, explicit native stacked bore'
    if N in [{'stock-shelf-second-key','shell-second-double-level-pin-56'},
             {'shell-drilled-stock-link','shell-second-double-level-pin-56'},
             {'perpendicular-anchor-key-56','shell-second-double-level-pin-56'},
             {'shell-drilled-stock-link','perpendicular-anchor-pin-40'},
             {'perpendicular-anchor-key-40','perpendicular-anchor-pin-40'}]:
        return 'explicit linked Y-axis stock seat'
    return None

def check(d):
    implicated=d['against_old_station_pins_or_bodies']+d['new_station_inters']
    approved=[];fail=[]
    for w in implicated:
        if t:=pairtype(w):approved.append({**w,'role':t})
        else:fail.append(w)
    def widths(r):
        vals=[x['projected_top_face_overlap_mm2'] for x in r['seat']]
        return [min(vals),max(vals)] if vals else [None,None]
    return {'position_y_mm':d['dy_mm'],'engine_angle_deg':d['theta_deg'],'z_drift_mm':d['dz_mm'],'parts':d['rigid_parts'],
      'declared_same_axis_stock_hits':approved,'unresolved_or_strict_other_pairs':fail,
      'stand_motion_mm':0,'commits':0,'signed_offsets':[{'offset_mm':r['offset_mm'],'strict_cube':r['strict'],'four_shoe_flat_area_min_max_mm2':widths(r)} for r in d['signed']]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-compact-gate.json');A=p.parse_args()
    report={'status':'HOLD_NO_REAL_FORCE_NO_CENTER_STAND_RELEASE','positions':[check(json.loads(x.read_text())) for x in A.inputs]}
    T=A.output.with_suffix('.tmp');T.write_text(json.dumps(report,indent=2)+'\n');T.replace(A.output)
    for r in report['positions']:print(r['position_y_mm'],len(r['declared_same_axis_stock_hits']),len(r['unresolved_or_strict_other_pairs']))
