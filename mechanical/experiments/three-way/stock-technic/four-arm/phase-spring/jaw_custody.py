"""Independent J shoulder positioned opposite old spring shaft; no inference of reverse drive."""
import json
from pathlib import Path
import numpy as np
import keeper16 as K
H=Path(__file__).resolve().parent
F,L,Q=K.F,K.L,K.Q
def pose(l,k,b,j_open):
    rows=K.rows(l,k,b)
    rows.append(L.put(43857,'J-independent-frame-keeper-unmounted',(-68. if j_open else -60.,-6.25,68.),F.P,color=4))
    hits=L.scan(rows,lambda a,z:'J-independent-frame-keeper-unmounted' in (a,z))
    return rows,hits
def main():
    tests=[]
    for name,l,k,b,j in [
       ('spring-released-J-closed-at-first-verified-shoulder',60,76,F.PRE,False),
       ('spring-released-J-closed-forced-certificate',60,76,F.POST,False),
       ('spring-released-J-open-both-proofs',60,76,F.POST,True),
       ('J-rearm-too-early-key-not-retracted',60,76,F.POST,False),
       ('J-rearm-after-key-retraction',60,76,F.PRE,False)]:
        rr,h=pose(l,k,b,j)
        tests.append(dict(name=name,l=l,keeper=k,B=b,J_verified_open=j,hard=h))
        print(name,h,flush=True)
        if name in ('spring-released-J-closed-forced-certificate','spring-released-J-open-both-proofs'):
            Q.C.mpd(rr,H/f'{name}.mpd')
    (H/'jaw-custody-audit.json').write_text(json.dumps(dict(status='HOLD; J receives no modeled actuator; no reverse jaw load or fixture gravity authorization',
       note='J is opened away from the spring shaft; combined positions are true rigid mesh only. A support latch that actually proves C is secured before enabling J opening is not installed.',
       poses=tests),indent=2)+'\n')
if __name__=='__main__':main()
