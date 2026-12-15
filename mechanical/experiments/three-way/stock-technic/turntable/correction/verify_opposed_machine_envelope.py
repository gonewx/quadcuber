#!/usr/bin/env python3
"""Substitute both native carriers in frozen cup action space (not attaching unproven mounts)."""
import json,subprocess,math,sys
import numpy as np
from scipy.spatial import ConvexHull, QhullError
from native_check import crossing
import build_opposed_12_fixture as op
b=op.b

def hull(n,nd=None):
    pts=np.unique((b.ac.tris(n['meshId'])@b.ac.c.a.CV).reshape(-1,3),axis=0)
    try:return pts[ConvexHull(pts).vertices]
    except QhullError:return pts

def main():
    coupled='--coupled' in sys.argv
    if coupled:
        import build_dual_APQ_opposed_12 as dual
        nd,*_=dual.build()
    else:
        nd,_=op.build()
    _,legacy,_=b.layout()
    static={k:n for k,n in legacy.items() if (n['parent']=='table' and n.get('meshId')) or k=='motor-table'}
    alln={**legacy,**nd};b.ac.N=alln
    attached=[k for k,n in nd.items() if n.get('partId')]
    targets=list(static)
    data={k:hull(alln[k]) for k in attached+targets}
    # Original linkage d²=4864−1536sin(a)+4608cos(a) has its exact minimum at 90°.
    d0,d1=math.sqrt(3328),math.sqrt(9472)
    F=lambda d:(d*d+512-6400)/(2*d)
    bh=math.sqrt(512-max(abs(F(d0)),abs(F(d1)))**2)
    rr=48/d0 + 24*(1+(6400-512)/(d0*d0))/bh
    ball={}
    ac_rate={}
    for k in attached:
        V=b.mv(alln[k],alln).reshape(-1,3)
        R=float(np.linalg.norm(V[:,1:]-[-48,0],axis=1).max())
        if k=='jaw-12t':R+=13.6 # covers its entire local spin around Z before the X coupling roll
        par=alln[k]['parent']
        if par=='crank-root':
            local=np.unique((b.ac.tris(alln[k]['meshId'])@b.ac.c.a.CV).reshape(-1,3),axis=0)
            R0,V0=b.ac.transform(alln[k],{}, {'crank':0})
            radius=float(np.linalg.norm((local@R0.T+V0)[:,1:]-[-48,-48],axis=1).max())
            ball[k]=radius
        elif par=='follower-root':
            radius=float(np.linalg.norm(V[:,1:]-[-32,-96],axis=1).max())
            ball[k]=radius*(48+math.sqrt(512)*rr)/80
        else:
            ball[k]=48+rr*R
        par=alln[k]['parent']
        ac_rate[k]=6.8*math.radians(30)/3.2 if k=='jaw-12t' else 1. if par in ('jaw-left','jaw-right') else 0.
    orbit={}
    for k in targets:
        V=b.mv(alln[k],alln).reshape(-1,3)
        orbit[k]=float(np.linalg.norm(V[:,[0,2]],axis=1).max()) if alln[k]['parent']=='table' else 0.
    js="""const m=require('./mechanism'),s=m.initial();
const fs=(N,fn)=>Array.from({length:N+1},(_,i)=>m.geom({...s,...fn(i/N)}));
console.log(JSON.stringify({
  'turn clockwise':fs(360,t=>({deckDeg:90*t,jaw:0})),
  'turn counterclockwise':fs(360,t=>({deckDeg:-90*t,jaw:0})),
  'hold and flip':fs(4500,t=>({crank:90*t,deckDeg:90,jaw:0})),
  'reseated release':fs(96,t=>({crank:90,deckDeg:90,jaw:12*t})),
  'open recover':fs(450,t=>({crank:90*t,deckDeg:90,jaw:12})),
  'reindex full yaw':fs(360,t=>({crank:20,deckDeg:360*t,jaw:0}))
}));"""
    pp=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    out={}
    for phase,seq in pp.items():
        minimum=1e6; at=None; hard={}; lower=1e6; wl=None
        crank_s=abs(seq[0]['crank']-seq[-1]['crank']) / (2*(len(seq)-1))
        deck_s=abs(seq[0]['table']-seq[-1]['table']) / (2*(len(seq)-1))
        jaw_s=abs(seq[0]['jaw_left']-seq[-1]['jaw_left']) / (2*(len(seq)-1))
        atole=np.array([math.radians(crank_s)*ball[k]+jaw_s*ac_rate[k] for k in attached])
        btole=np.array([math.radians(deck_s)*orbit[k] for k in targets])
        for i,p in enumerate(seq):
            p['jaw_gear']=float(p['jaw_left'])*30/3.2
            bb={};f={}; b.ac.N=alln
            for k,P in data.items():
                R,w=b.ac.transform(alln[k],f,p)
                X=P@R.T+w
                bb[k]=[X.min(0),X.max(0)]
            l,h=map(np.array,zip(*(bb[k] for k in attached)))
            w,z=map(np.array,zip(*(bb[k] for k in targets)))
            dd=np.maximum(l[:,None]-z[None],w[None]-h[:,None]).max(2)
            ix,jx=np.unravel_index(np.argmin(dd),dd.shape)
            if dd[ix,jx]<minimum:
                minimum=float(dd[ix,jx]);at={'pair':[attached[ix],targets[jx]],'sample':i}
            proof=dd-atole[:,None]-btole[None,:]
            a0,b0=np.unravel_index(np.argmin(proof),proof.shape)
            if proof[a0,b0]<lower:
                lower=float(proof[a0,b0]);wl=[attached[a0],targets[b0],i]
            for u,v in zip(*np.where(dd<-1e-7)):
                k,j=attached[u],targets[v];key=k+' + '+j
                if key in hard:continue
                witness=crossing(b.mv(alln[k],alln,p),b.mv(alln[j],alln,p))
                if witness:hard[key]={'sample':i,'world_mm':witness}
        out[phase]={'samples':len(seq),'worst_AABB_mm':round(minimum,6),'nearest':at,'nonmating_strict_crossings':hard,'continuous_lower_mm':round(lower,6),'continuous_pair_sample':wl}
        print(phase,out[phase],flush=True)
    result={'includes_actual_dual_APQ_local_constraints':coupled,'test':out,'limit':'Right and left original 12-mm fixtures in old 56-mm cup sequence coordinates, no mechanical pretension, input mounting, OEM coupled case or actual force. Lipschitz bounds per part minus half sample increments cover continuous clearance to all tested cup/case surfaces. They are not manufactured clearances.',
            'smooth_motion_analytic_roll_bound_rad_per_rad':rr,'inboard_retention_release':False,'physicalAcceptance':False}
    (b.here/('dual-apq-machine-envelope.json' if coupled else 'opposed-12-machine-envelope.json')).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
