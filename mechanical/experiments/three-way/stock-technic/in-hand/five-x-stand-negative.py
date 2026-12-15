"""Compulsory no-down gate negative: ideal cube is not allowed to rotate while stand remains up."""
from __future__ import annotations
import json, math
from pathlib import Path

def calculate():
    out=[]
    for a in [-15,-5,-1,-.25,0,.25,1,5,15]:
        t=math.radians(a)
        rows=[]
        for z in [-8,8]:
            # Inverse X rotation in world coordinates y=-28, z=cap center.
            # The permitted oriented cube projects its lower horizontal stock
            # face back to local y=-28. This checks its flat ideal slab only.
            top=float(-28*math.cos(t)+z*math.sin(t))
            side=float(28*math.sin(t)+z*math.cos(t))
            value=round(top+28,8)
            rows.append({"cap_z_mm":z,"cap_top_y_mm":-28,"is_projection_in_face":abs(side)<28,
                         "signed_ideal_volume_intrusion_mm_along_face_normal":value})
        out.append({"attempted_cube_roll_deg":a,"status":"REJECT" if a else "SEATED_TANGENT_ONLY","caps":rows})
    return {"center_is_fixed":True,"signed_positive_means_intrusion":True,"zero_is_tangent":True,"evidence":"Rigid analytic negative only, not contact force or actual allowed angle.","angles":out}

if __name__=="__main__":
    Path(__file__).with_name("five-x-stand-negative.json").write_text(json.dumps(calculate(),indent=2)+"\n")
