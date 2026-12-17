"""Original module B, only one reversible bridge type and one intact zero-pose state."""
from pathlib import Path
import json
import sys

root = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from mechanical import candidate as C

shader = root / "mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py"
geom={}
exec(compile(shader.read_text(),"native_check.py","exec"),geom)
items=[p for p in C.state_parts({},candidate=True) if p.arm=="B"]
assert len(items)==167
original=[C.world(p) for p in items]
beam=C.mesh("32523.dat") @ C.m.BEAM_Z_HOLES_X.T * .4
paired={(-1,-8):(34,116),(-1,8):(36,117),(1,-8):(37,118),(1,8):(39,119)}
rows=[]
for (side,y), mates in paired.items():
    assert all(items[j].name=="6558.dat" for j in mates)
    for x in [20,24,28,32]:
        proposed=beam+[side*x,y,-104]
        hits=[]
        for j,p in enumerate(original):
            if j not in mates:
                pt=geom["crossing"](proposed,p)
                if pt is not None:
                    hits.append({"Bindex0":j,"part":items[j].name,"strictPoint_mm":pt})
        assert hits and any(h["part"] not in ("95658.dat","3648b.dat") for h in hits)
        rows.append({"center_mm":[side*x,y,-104],"onlyNamedMates":mates,"strictNonmating":hits})
print(json.dumps({"status":"REJECT_STRAIGHT_32523_BRIDGE","nativeBInstanceCount":len(items),
                  "oldRotorAndStatorCenter_mm":[0,0,-104],"oldPinRowsZ_mm":[-112,-96],
                  "outerEndOfRotorPinAbsX_mm":28,"positions":rows,
                  "positiveHoldingProved":False},ensure_ascii=False))
