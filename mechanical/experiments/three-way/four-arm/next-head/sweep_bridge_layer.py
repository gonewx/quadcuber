"""Original and bridge heads; exact continuous quarter/half neighbor layer union.
Run in native LDraw coordinates, canonical held L occupies the opposite -X face.
The hard/soft CAD model is rigid in this geometry run. No actual fit limits.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import sweep_rig as R

S=R.old
SCENES={
 'nominal':(0.,0.,0.,0.),'sample-half-mm-1deg':(.5,1.,0.,0.),
 'chosen-positive':(1.,2.,0.,0.),'chosen-negative':(-1.,-2.,0.,0.),
 'compounded-opposite-sign-positive':(1.,-2.,0.,0.),'compounded-opposite-sign-negative':(-1.,2.,0.,0.),
 'combination-with-sag':(.8,2.,-.5,0.),'residual-stroke':(1.,2.,0.,.4),
 'extra-displacement-sensitivity':(1.5,3.,0.,0.)
}


def run(variant,scenario,params):
    dz,roll,dy,stroke=params
    parts=R.arm_parts(variant,'L',stroke,0.,dz,roll,dy)
    p=[q for q in parts if q.role=='rotor']
    sides={}
    for key,sign in (('positive',1),('negative',-1)):
        families={"hard":None,"rubber":None}
        hits=[]
        for q in p:
            extent,point,idx=S.extremum(q.tri,S.RADIUS,sign)
            if point is None:continue
            if extent>=S.HALF:
                if (sign*q.tri[:,:,2]).min()>=S.HALF:continue
                raise ValueError("Need far boundary clipping for this case")
            margin=S.LAYER-extent
            wit=S.math_witness(q.tri,sign) if margin<-1e-6 else None
            item={"id":q.id,"part":q.part,"margin_mm":margin,"triangle":idx,
                  "limit_point_mm":point.tolist(),"strict_witness":wit}
            if families[q.kind] is None or families[q.kind]["margin_mm"]>margin:
                families[q.kind]=item
            if wit is not None:
                hits.append(dict(item,material=q.kind))
        sides[key]={"nearest":families,"witnessed":hits}
    return {"variant":variant,"scenario":scenario,"params":{"z_offset_mm":dz,"roll_deg":roll,"y_offset_mm":dy,"pushrod_stroke_mm":stroke},
            "scope":{"arm":"canonical L held 0°","part_count":len(p),"triangle_count":sum(len(q.tri) for q in p)},
            "sides":sides}


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("-o","--output",type=Path)
    cp=a.parse_args()
    out={"scope":__doc__,"method":"All placed triangles tested; stable stationary holder relative to exact 56mm square slab. Radius=28*sqrt(2), axial width from actual 56/3. Triangle-disc analytic extrema incl edge and face maxima; strict witness checked in an ideal cube-layer solid. Both signed quarter and both signed half turns share the union. Not all other stages, manufactured fit or structural/gripping proof.",
         "assembly_evidence":"Same exported custom solid mesh and native stock as head_model.py; compared against archived original C.module() without substituting R6 wheel.",
         "results":[run(v,n,p) for v in ('original','bridge') for n,p in SCENES.items()]}
    m=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if cp.output:cp.output.write_text(m)
    else:print(m,end="")
