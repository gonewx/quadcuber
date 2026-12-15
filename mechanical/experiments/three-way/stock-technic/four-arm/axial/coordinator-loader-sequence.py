"""Replay 60° loader release into a proposed telescoping 16mm empty-return route.

Real native moving surfaces and retained surfaces. The 16-mm bearing coupling
is not implemented by the pose offset: host intersections are explicitly kept.
No measured contact, shaft continuity, deck force, or controller authorization.
"""
from __future__ import annotations
import importlib.util
import json
from functools import lru_cache
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("r",P/"coordinator-narrow-root.py")
R=importlib.util.module_from_spec(s)
s.loader.exec_module(R)
import two_oem_stop48 as O
import two_angle_window as Q
import sweep_samples as SAT

V=16.
OPEN=1.
HOLD=.5757067670822144
CUBE=np.full(3,28.)
TRAY=48.8

def native(row,vec=None):
    x=row["triangles_mm"]
    return (row["id"],row["part_id"],x if vec is None else x+vec)

def moves(p):
    return p["group"]=="stock-front" and "short-backbone" not in p["id"]

@lru_cache(None)
def native_parts(arm,opening,roll):
    return tuple(R.parts(arm,opening,roll,fixed=True))

@lru_cache(None)
def tray():
    return tuple((id,n,t) for id,n,t,kind in O.fixture(TRAY))

@lru_cache(None)
def sideways_frame():
    return tuple(native(q) for arm in "FB" for q in native_parts(arm,HOLD,60.))

def first_cube(seq):
    for p,n,x in seq:
        keep=np.flatnonzero(np.all(x.max(axis=1)>-CUBE,axis=1)&np.all(x.min(axis=1)<CUBE,axis=1))
        for j in keep[SAT.sat(x[keep],CUBE)<1e-8]:
            q=SAT.interior(x[j],CUBE)
            if q is not None:
                if (depth:=float((CUBE-np.abs(q)).min()))>1e-8:
                    return {"part_id":p,"part":n,"depth_mm":depth,"triangle_witness_mm":q.tolist()}
    return None

def pose(roll,retreat):
    out={}
    for arm in "LR":
        rows=native_parts(arm,OPEN,roll)
        shift=np.array([(-1. if arm=="L" else 1.)*retreat,0.,0.])
        new=tuple(native(p,shift if moves(p) else None) for p in rows if p["rotating"])
        changed=tuple(native(p,shift) for p in rows if moves(p))
        retained_attachment=tuple(native(p) for p in rows if not moves(p))
        # Parent/host intersections are diagnostically separate from trajectory:
        # a shifting nose with no modeled linear coupling can be impossible
        # even if cube/adjacent/tray contacts are geometrically relieved.
        out[arm]={"cube":first_cube(new),"perpendicular_FB_intersection":Q.first(new,sideways_frame()),
                  "lower_tray_intersection":Q.first(new,tray()),
                  "moving_nose_to_unmodified_parent":Q.first(changed,retained_attachment)}
    return dict(roll=roll,retreat_mm=retreat,details=out)

def select(retreat):
    steps=[
      ("initial_open_LR_FB_holding_60", [(60.,0.)]),
      ("withdraw_LR_while_FB_holds",[(60.,float(d)) for d in np.linspace(0.,retreat,9)]),
      ("return_LR_to_zero_open_while_withdrawn",[(float(a),retreat) for a in np.linspace(60.,0.,13)]),
      ("approach_forward_at_zero_open",[(0.,float(d)) for d in np.linspace(retreat,0.,9)])
    ]
    rows=[]
    for label,args in steps:
        aggregate=[]
        for a,d in args:
            state=pose(a,d)
            aggregate.append(state)
        result={axis:next((x for x in aggregate if any(y[axis] for y in x["details"].values())),None)
                for axis in ["cube","perpendicular_FB_intersection","lower_tray_intersection","moving_nose_to_unmodified_parent"]}
        print(label,len(args),{k:None if v is None else (v['roll'],v['retreat_mm']) for k,v in result.items()},flush=True)
        rows.append(dict(stage=label,num_of_poses_checked=len(args),first_witness_by_class=result,
                         samples=aggregate))
    return rows

if __name__=='__main__':
    R.BASE.assets()
    x={"scope":__doc__,"status":"HOLD_UNMODELED_LOAD_AND_NOSE_GUIDE",
       "inputs":{"branch":"60° isolated loader; nominal press geometry only for F/B", "fb_open_fraction":HOLD,
                 "tray_drop_mm":TRAY,"rotating_near_nose_retract_mm":V},"phases":select(V)}
    (P/"narrow-root"/"loader-sequence-16mm.json").write_text(json.dumps(x,indent=2)+"\n")
