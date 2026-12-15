"""Signed 3-axis ideal-feed tolerance, true stock bare vertical module only."""
from __future__ import annotations
import json
from math import radians,sin,isfinite
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
import sys

def _native():
    if (P.parent/'nose16'/'nose24.py').exists():
        stock=P.parent
        sys.path[:0]=[str(stock/'nose16'),str(stock/'checks')]
    else:
        root=Path('/tmp/qc-stock-only')
        sys.path[:0]=[str(root/'one'/'nose24'),str(root/'two')]
    import nose24 as N
    import sweep_samples as SAT
    return N,SAT

def bounds_each_axis(cube_mm,euler_each_deg,translation_each_mm):
    if not all(isinstance(x,(float,int)) and not isinstance(x,bool) and isfinite(x)
               for x in (cube_mm,euler_each_deg,translation_each_mm)):
        raise ValueError("Require finite positive cube and nonnegative signed bounds.")
    if cube_mm<=0 or not 0<=euler_each_deg<45 or translation_each_mm<0:
        raise ValueError("This screen uses separate per-axis bounded Euler angles below 45 degrees.")
    s=sin(radians(euler_each_deg))
    # Rz(gamma) Ry(beta) Rx(alpha): X row abs sum <=1+2s+2s²;
    # Z row abs sum <=1+2s. This bounds all angles in the intervals,
    # including signed combinations and interior values.
    return (cube_mm/2.*(1.+2.*s+2.*s*s)+translation_each_mm,
            cube_mm/2.*(1.+2.*s)+translation_each_mm)

def witness_x96():
    h=np.array([28.,67.,28.])
    c=np.array([0.,-39.,0.])
    N,sat=_native()
    y=N.C.m.ARM_ROT['L']
    origin=y@np.array([-96.,0.,0.]); rot=y@N.rX(90.)
    parts=(("L:"+p['id'],p['part'],N.mesh(p)@rot.T+origin) for p in N.one(16.,0.,True))
    for name,part,tri in parts:
        x=tri-c
        inds=np.flatnonzero(np.all(x.max(axis=1)>-h,axis=1)&np.all(x.min(axis=1)<h,axis=1))
        score=sat.sat(x[inds],h)
        for i in inds[score<1e-8]:
            p=sat.interior(x[i],h)
            if p is not None:
                d=float((h-np.abs(p)).min())
                if d>1e-8:
                    return {"part_id":name,"part":part,"point_native_mm":(p+c).tolist(),"prism_depth_mm":d}
    return None

def main():
    N,_=_native()
    cases={}
    detail={}
    for s in (0.,8.,16.):
        rec={}
        for phi in (0.,90.):
            rec[phi]={p['id']: float(N.mesh(p)[:,:,0].max()) for p in N.one(s,phi,s==16.)}
        assert rec[0.].keys()==rec[90.].keys()
        assert all(abs(rec[0.][k]-rec[90.][k])<1e-7 for k in rec[0.])
        cases[s]=rec[0.]
        key=max(rec[0.],key=rec[0.].get)
        detail[str(s)]={"max_fixed_or_moving_front_U_mm":rec[0.][key],"id":key}
    # A sanity check for inspected x=constant or affine-in-s position
    # equations and only-Rx roll in the actual One native constructor.
    for k in cases[8.]:
        assert abs(cases[8.][k]-(cases[0.][k]+cases[16.][k])/2.)<1e-7
    U=max(max(cases[t].values()) for t in (0.,16.))  # end docks included
    x_bound,z_bound=bounds_each_axis(56.,2.,1.)
    pt=witness_x96()
    assert pt is not None
    data={"status":"HOLD_ACTUAL_ARM_BRIDGE_FLOOR_FORCE_AND_GRIP",
          "model":"One's native 105-piece bare modules, X104 world origin along axes, each housing indexed +90°. Local U coordinate does not change with rX phase. Inspected constructor moves axial rows by constant/affine s and introduces manual dock rows only at s=16. Vertical centreline itself may have any Y within geometry. No new bridge/feet/wiring/EV3/jaws.",
          "assumed_signed_tests":{"cube_size_mm":56.,"Rx_Ry_Rz_independent_each_deg":2.,"signed_translation_axis_mm":1.,"factor_order":"Rz Ry Rx"},
          "verified_native_u_extrema":detail,
          "near_face_boundary_mm":104.-U,
          "max_signed_cube_half_extent_x_mm":x_bound,"max_signed_cube_half_extent_z_mm":z_bound,
          "conservative_approach_axis_clearances_mm":{"R_and_L":104.-U-x_bound,"F_and_B":104.-U-z_bound},
          "rejected_x96_continuous_vertical_prism_56mm_witness":pt,
          "bounds_limit":"Mathematical axial separation of bare CAD only, not the moving final lid or measured machining/play. Actual cube sizes, out-of-square feet, spring/wire and connector geometry remain conditional."}
    assert min(data['conservative_approach_axis_clearances_mm'].values())>0.
    (P/'narrow-root'/'true-vertical-infeed-tolerance.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data,indent=2))

if __name__=='__main__':main()
