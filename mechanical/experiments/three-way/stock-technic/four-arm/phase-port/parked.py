"""Counterexample: fixed parking slack does not acquire the outboard slide automatically."""
from pathlib import Path
import json
import outboard as O
H=Path(__file__).resolve().parent
def main():
    out=[]
    for t in (130.,115.,100.,90.,80.,75.,72.,70.,O.FRONT):
        p=O.pieces(t)
        z=next(q for q in p if q['id']=='aux-free-41665-slot-unmounted')
        z['xyz_mm'][0]=float(O.point(O.FRONT)[2][0])
        hit=O.L.scan(p,lambda a,b:set((a,b))=={'aux-free-41665-slot-unmounted','aux-pin-to-slot'})
        out.append(dict(theta_deg=t,requested_slide_X_mm=O.L.axial(__import__('math').radians(t),24)[0],
               parked_follower_hit=hit))
        print(t, hit,flush=True)
        if t==72.:
            O.Q.C.mpd(p,H/'outboard-REJECTED-static-parked-follower.mpd')
    (H/'parked-entry-audit.json').write_text(json.dumps({'status':'HOLD; permanent parked same-shaft follower fails to acquire', 'probe':out},indent=2)+'\n')
if __name__=='__main__':main()
