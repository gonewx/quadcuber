"""Actual rigid shock components, pin sockets, and sign of ideal spring torque. No load force or release."""
from __future__ import annotations
import argparse,importlib.util,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("io",H/"five-ev3-medium-audit.py")
io=importlib.util.module_from_spec(s);s.loader.exec_module(io)
t=importlib.util.spec_from_file_location("geo",H/"five-x-module-audit.py")
g=importlib.util.module_from_spec(t);t.loader.exec_module(g)
b=importlib.util.spec_from_file_location("toe",H/"five-x-tolerant-b-audit.py")
toe=importlib.util.module_from_spec(b);b.loader.exec_module(toe)
def mk(p,shape):
    p["mesh"]=shape;p["bbox"]=g.native.bb(shape)
    return p
def run(root):
    refs=io.load("five-x-tolerant-c.cjs",root);parts=refs.pop("parts")
    for p in parts:mk(p,np.array(p.pop("positions")).reshape(-1,3,3))
    H=np.array(refs["pivot"],dtype=float)
    A=np.array(refs["fixed_eye"],dtype=float)
    B=np.array(refs["mobile_eye"],dtype=float)
    B_states=json.loads(Path(__file__).with_name('five-x-tolerant-b-audit.json').read_text())["ideal_cube_contact_demands"]
    def record(theta):
        P=toe.zrot(B.reshape(1,3),theta,H)[0]
        compression=refs["native_free_eye_to_eye_mm"]-float(np.linalg.norm(P-A))
        f=(P-A)/np.linalg.norm(P-A);torque=float(np.cross(P-H,f)[2])
        angle=math.degrees(math.atan2(P[1]-A[1],P[0]-A[0]))+90.
        ps=[]
        for p in parts:
            q=dict(p)
            if p["group"] in {"shock-shell","shock-piston"}:
                c=A if p["group"]=="shock-shell" else P
                q=mk(q,toe.zrot(np.array(p["local_mesh"]).reshape(-1,3,3),angle,np.zeros(3))+c)
            if p["group"]=="moving-toe":q=mk(q,toe.zrot(p["mesh"],theta,H))
            ps.append(q)
        hits=[]
        for i,p in enumerate(ps):
            for q in ps[i+1:]:
                if h:=g.collides(p,q):
                    pair={p["id"],q["id"]}
                    if pair=={"shock-anchor-native-shell","shock-anchor-native-piston"}:
                        w=np.array(h["point_mm"]); axis=(P-A)/np.linalg.norm(P-A)
                        along=float(np.dot(w-A,axis)); error=float(np.linalg.norm(w-(A+along*axis)))
                        h["piston_guide_distance_from_axis_mm"]=round(error,6)
                        h["classification"]="named native telescoping interface" if error<=2.5 and 0<along<40 else "unresolved rigid shock body"
                    elif any(a.endswith("fixed-eye-axle") for a in pair):
                        h["classification"]="named real eye bore and axle"
                    elif h["a_interface"]==h["b_interface"]=="body":
                        h["classification"]="unresolved body/body"
                    else:
                        h["classification"]="named joint/fit pending bench"
                    hits.append(h)
        return {"toe_angle_deg":theta,"mobile_eye_xyz_mm":P.round(7).tolist(),
                "center_dist_mm":round(float(np.linalg.norm(P-A)),7),
                "compress_mm_relative_official_free_pose":round(compression,7),
                "virtual_torque_z_Nmm_for_unit_axial_spring_force":round(torque,7),"strict_real_parts":hits}
    data=[]
    for y in [-.25,0,.25]:
        theta=next(x["touch_angle_deg"] for x in B_states if x["assumed_cube_offset_mm"]==[0,y,0])
        data.append({"reference_cube_shift_y_mm":y,**record(theta)})
    return {**refs,"status":"HOLD_NOT_INTEGRATED","parts":len(parts),"static_neutral":record(0),"signed_y_requested_toe_angles":data,
        "payload_transfer_allowed":False,"scope":"The sign of torque from an ideal unit extending force is geometric only. Native hard elements modeled; source-free coil shape is not deformed. Shock spring rate, available travel, mounting to full V5 and left and right preload not measured."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=H/"five-x-tolerant-c-audit.json");a=p.parse_args()
    t=a.output.with_suffix(".tmp");t.write_text(json.dumps(run(a.root),indent=2)+"\n");t.replace(a.output)
