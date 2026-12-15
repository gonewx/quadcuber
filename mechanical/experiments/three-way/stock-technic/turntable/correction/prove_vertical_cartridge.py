#!/usr/bin/env python3
"""Bound between-sample clearance of the vertical fixed-tire cartridge against the original cup."""
import json, math, subprocess
import numpy as np
import verify_cartridge as c

def main():
    b=c.b
    nd,names,_=c.layout('vertical')
    under=[k for k,n in nd.items() if n.get('meshId') and n['parent']=='table']
    def home(k):
        return np.unique(b.mv(nd[k],nd).reshape(-1,3),axis=0)
    C={k:home(k) for k in names}
    D={k:home(k) for k in under}
    # Same analytic derivative proof as verify_motion.py. Bounding every vertex's travel bounds
    # any AABB face, so a positive remainder is a continuous proof for this isolated pair group.
    dmin,dmax=math.sqrt(3328),math.sqrt(9472)
    r,s=math.sqrt(512),80
    m=lambda d:(d*d+r*r-s*s)/(2*d)
    hmin=math.sqrt(r*r-max(abs(m(dmin)),abs(m(dmax)))**2)
    roll_rate=48/dmin+24*(1+(s*s-r*r)/(dmin*dmin))/hmin
    cart_speed={k:48+float(np.linalg.norm(P[:,1:]-[-48,0],axis=1).max())*roll_rate for k,P in C.items()}
    cup_speed={k:float(np.linalg.norm(P[:,[0,2]],axis=1).max()) for k,P in D.items()}
    motors={k:home(k) for k in ('motor-table',)}
    proposed=[
        ('held flip cup=90',4500,0,90,90,90,0,0),
        ('release seated at 90',128,90,90,90,90,0,16),
        ('empty head return',360,90,0,90,90,16,16),
        ('clamp approach home',128,0,0,0,0,16,0),
        ('full cup yaw under held cube',360,0,0,0,360,0,0),
        ('lift to re-index cup=0',320,0,20,0,0,0,0),
        ('lift to re-index cup=90',320,0,20,90,90,0,0),
        ('re-index full cup yaw with head at 20',720,20,20,0,360,0,0),
    ]
    inputs=json.dumps(list(map(lambda x:x[1:],proposed)))
    script=f"""const m=require('./mechanism.js');
console.log(JSON.stringify(({inputs}).map(([N,a,z,d,e,j,h])=>[
 Array.from({{length:N+1}},(_,i)=>m.linkage(a+(z-a)*i/N))
])));"""
    routes=json.loads(subprocess.check_output(['node','-e',script],cwd=b.td,text=True))
    out={}
    def rotate(P,axis,ang):
        M=np.array(b.d.mat(b.d.rot(axis,ang)))
        return P@M.T
    for conf,(route,) in zip(proposed,routes):
        name,N,a,z,d,e,j,h=conf
        ac_step,dc_step,jc_step=abs(z-a)*math.pi/(180*N*2),abs(e-d)*math.pi/(180*N*2),abs(h-j)/(2*N)
        tol=np.array([cart_speed[k]*ac_step+jc_step for k in C])
        Btol=np.array([cup_speed[k]*dc_step for k in D]+[0 for k in motors])
        worst=1e6; witness=None; minimum_sample=1e6
        for i,g in enumerate(route):
            theta=d+(e-d)*i/N; jaw=j+(h-j)*i/N
            P0=np.array([0,*g['center']])
            def jaw_sign(k):return -1 if k.startswith('vertical--1') else 1
            parts=[rotate(P,'x',g['roll'])+P0+[jaw_sign(k)*jaw,0,0] for k,P in C.items()]
            trays=[rotate(P,'y',theta) for P in D.values()]+list(motors.values())
            al,ah=map(np.array,zip(*[(P.min(0),P.max(0)) for P in parts]))
            bl,bh=map(np.array,zip(*[(P.min(0),P.max(0)) for P in trays]))
            g=np.maximum(al[:,None,:]-bh[None,:,:],bl[None,:,:]-ah[:,None,:]).max(2)
            minimum_sample=min(minimum_sample,float(g.min()))
            certify=g-tol[:,None]-Btol[None,:]
            k,p=np.unravel_index(np.argmin(certify),certify.shape); safe=float(certify[k,p])
            if safe<worst:
                worst=safe
                witness={'parts':[names[k],(under+list(motors))[p]],'fraction':i/N,'sample_gap_mm':round(float(g[k,p]),6)}
        out[name]={'sample_count':N+1,'continuous_gap_lower_mm':round(worst,6),'nearest':witness,
                   'worst_sample_gap_mm':round(minimum_sample,6),'accepted_collision_bound_only':worst>0}
        print(name,out[name],flush=True)
    report={'checks':out,'physicalAcceptance':False,
      'closed_gate':['rack attachment and antirotation guides','stock independent hard travel stops','physical preload, traction, feedback, no-drop'],
      'proof_boundary':'New stock cartridge components vs original rotating cup and corrected EV3 outer assembly; not the full assembled machine.'}
    (b.here/'vertical-continuous-proof.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    assert all(v['accepted_collision_bound_only'] for v in out.values()),report
if __name__=='__main__':main()
