"""Native part records for the provisional one-Geekservo equalizer fixture."""
import importlib.util
import itertools as I
import json
from pathlib import Path

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('audit',P/'coordinator-equalizer-audit.py')
A=importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

def main():
    A.M.B5.assets()
    vals=[]
    for offset,beta in [(-.5,None),(0.,None),(.5,None),(0.,13.),(0.,16.),(0.,20.),(0.,25.)]:
        parts=A.M.rows(offset,True,True,beta)
        for p in parts:
            p['t']=A.M.C.mesh(p['part'])*.4@p['r'].T+p['p']
        out=[];checks=0
        for a,b in I.combinations(parts,2):
            if not A.bbox_hit(a['t'],b['t']): continue
            if not any(p['label'].startswith(('bench ','provisional')) for p in (a,b)): continue
            checks+=1
            h=A.S.mesh_cross(a['t'],b['t'])
            if h is not None:
                line=A.emit(a,b,h)
                line['origins_mm']=[p['p'].tolist() for p in (a,b)]
                out.append(line)
        vals.append(dict(assumed_dy_mm=offset,open_symmetric_beta_deg=beta,number_supported_pair_tests=checks,native_witnesses=out))
        print(offset,beta,checks,len(out),flush=True)
    (P/'equalizer'/'equalizer-drive-native.json').write_text(json.dumps({
      "status":"HOLD","scope":"Raw intersections; even known simultaneous axle/round-bore/press-fit contacts shown rather than hidden. Actual Geekservo vendor dimensions, fixture anchoring and load not certified.",
      "poses":vals},indent=2)+'\n')
if __name__=='__main__':main()
