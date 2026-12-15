#!/usr/bin/env python3
"""Reproduce strict fixed structural crossings of the case, excluding the EV3 rotating red hub."""
import json,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
td=root/'mechanical/experiments/three-way/turntable'
sys.path.insert(0,str(td))
import audit_complete as c
import audit_contact_pairs as x
rev=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
assert rev=='dd9887f89cb694b91a218a5c93368be3f4a5aa34',rev
f=json.loads(subprocess.check_output(['node','-e',"const m=require('./mechanism.js');console.log(JSON.stringify(m.geom({...m.initial(),jaw:0})))"],cwd=td,text=True))
coords={}
A=x.mesh(x.N['motor-table'],x.tris('99550c01.dat')@c.a.CV,coords,f)
names=['ring-bearer--8--56','ring-bearer-8--56','cross-bed-1--64-0','cross-bed-1--80-48','cross-bed-1--64-48','cross-pin-8-48']
out={}
for n in names:
 B=x.mesh(x.N[n],x.tris(x.N[n]['meshId'])@c.a.CV,coords,f)
 out[n]=x.crossing(B,A) or x.crossing(A,B)
assert all(out.values()),out
print(json.dumps({'source_sha':rev,'mesh':'99550c01.dat native vehicle motor case only, excludes 99617c01.dat output hub','strict_triangle_crossings_mm':out,'physicalAcceptance':False},ensure_ascii=False,indent=2))
