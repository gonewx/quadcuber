"""Excluding a hypothetical cube edge strip from B5 load-bearing flat contact."""
from __future__ import annotations
import importlib.util
import json
from math import radians, isfinite
from pathlib import Path

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("eq",P/"coordinator-equalizer.py")
E=importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
clip=E.B.S.poly_clip

def polys(beta,side,dx,dy,band):
    if band<0. or band>=56./3. or not all(isfinite(x) for x in (beta,dx,dy,band)) or side not in (-1,1):
        raise ValueError("Need finite case and a nonempty 56 mm hypothetical band.")
    parts=E.B5.pad_at(radians(beta),side)+[dx,dy,0.]
    for triangle in parts:
        q=triangle
        for axis,plane,sign in ((0,-28.+band,-1),(0,-56./6,1),(2,-56./6,-1),(2,56./6,1)):
            if len(q): q=clip(q,axis,plane,sign)
        if len(q): yield q

def gap(beta,side,dx,dy,band):
    return min((side*p[1]-28. for tri in polys(beta,side,dx,dy,band) for p in tri),default=None)

def threshold(beta,side,dx,dy):
    out=max((p[0]+28. for tri in polys(beta,side,dx,dy,0.) for p in clip(tri,1,side*28.,side)),default=None)
    return out

def main():
    values=[]
    for dy in (-.5,0.,.5):
        e=E.measure(dy)
        for dx in (-1.,0.,1.):
            for i,side in enumerate((-1,1)):
                beta=e["beta_degrees"][i]
                values.append(dict(assumed_normal_shift_mm=dy, assumed_approach_axis_shift_mm=dx,side=side,
                  beta_deg=beta,clearance_mm_for_band={str(b):gap(beta,side,dx,dy,b) for b in [0.,.5,1.,1.5,2.,2.5,3.]},
                  last_excluded_band_with_any_rigid_plane_intersection_mm=threshold(beta,side,dx,dy)))
    data={"status":"HOLD_REAL_CUBE_AND_CONTACT_LOAD",
          "scope":"Nominal native CAD explores pure hypothetical exclusion of a band at the approaching outer edge. The band is not a round-edge shape, material curve, official tolerance, or measurement. A positive separation indicates no planar contact in the retained area in this case; an edge or chamfer may touch in reality, but this is not known to retain the layer.",
          "model":"B5 real LEGO 45590 triangles, double cradle differential kinematics re-solved per signed normal displacement to match ideal zero-strip 0.15 mm CAD target.",
          "values":values}
    out=P/"equalizer"/"equalizer-flat-contact.json"
    out.write_text(json.dumps(data,indent=2)+"\n")
    for z in values:
        if z["assumed_normal_shift_mm"]==0. and z["side"]==1:
            print(z["assumed_approach_axis_shift_mm"],z["last_excluded_band_with_any_rigid_plane_intersection_mm"],z["clearance_mm_for_band"]["1.5"])
if __name__=='__main__':main()
