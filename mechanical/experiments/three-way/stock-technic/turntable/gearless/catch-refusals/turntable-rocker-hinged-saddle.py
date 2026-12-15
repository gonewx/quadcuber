"""Test a folded/unfolded actual OEM shelf target; no passive linkage or motor commands provided."""
import importlib.util,json,math,subprocess
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('s',P/'turntable-rocker-following-saddle.py');d=importlib.util.module_from_spec(s);s.loader.exec_module(d)
r=d.r
def geometry(q,fold):
    nodes,known=d.saddle(q)
    for a in nodes:
        if not a['id'].startswith('safety-follow-shelf-'):continue
        sign=1. if a['id'].startswith('safety-follow-shelf-R') else -1.
        ph=math.radians(-sign*fold)
        c=math.cos(ph);ss=math.sin(ph); Q=np.array([[c,-ss,0.],[ss,c,0.],[0.,0.,1.]])
        ctr=np.array([(51.+q)*sign,-32.,a['xyz_mm'][2]])
        a['xyz_mm']=(a['xyz_mm']-ctr)@Q.T+ctr
        a['rot']=Q@a['rot']
    return nodes,known
def phases():
    js="""const m=require('./mechanism'),s=m.initial();
const g=(n,st)=>Array.from({length:n+1},(_,i)=>m.geom({...s,...st(i/n)}));
console.log(JSON.stringify({
 held:g(36,t=>({deckDeg:90,crank:90*t,jaw:0})),
 folded_bottom:g(24,t=>({deckDeg:-180+360*t,crank:0,jaw:0})),
 folded_lower_open:g(12,t=>({deckDeg:90,crank:0,jaw:12*t}))
}));"""
    return json.loads(subprocess.check_output(['node','-e',js],cwd=r.B.td))
def main():
    A=r.assembly();r.B.ac.N=A;F=phases()
    names=[k for k,n in A.items() if n.get('meshId') and not r.dropped(k,'v3')]
    t={}
    for k in names:
        p=A[k]
        part='99550c01.dat' if k in ('motor-table','motor-rocker') else p['meshId']
        aa=r.native(part)@r.CV;lo,hi=r.bounds(aa);t[k]=(aa,(hi+lo)/2.,(hi-lo)/2.)
    rows={}
    for span,poses in F.items():
        curve=[]
        for i,p0 in enumerate(poses):
            p=dict(p0);p['jaw_gear']=0.
            ct={};R,v=r.B.ac.transform(A['coupler'],ct,p)
            poses_mesh={}
            bounds=[]
            knownmesh=[]
            for k in names:
                Q,ofs=r.B.ac.transform(A[k],ct,p);aa,cen,rad=t[k]
                m=Q@cen+ofs;b=abs(Q)@rad
                knownmesh.append((Q,ofs))
                bounds.append((m-b,m+b))
            lo=np.array([a for a,b in bounds]);hi=np.array([b for a,b in bounds])
            qs=[]
            for f in (range(0,91,15) if span=='held' else [90]):
                S,allowed=geometry(p['jaw_left'],f);n=[]
                for a in S:
                    k=a['id'];T=r.mesh(a)@R.T+v
                    L,H=r.bounds(T);g=np.maximum(L-hi,lo-H).max(1)
                    pair=[]
                    for j in np.flatnonzero(g<-1e-7):
                        key=names[j]
                        if frozenset((k,key)) in allowed:continue
                        if key not in poses_mesh:
                            Q,ofs=knownmesh[j];poses_mesh[key]=t[key][0]@Q.T+ofs
                        hit=r.crossing(T,poses_mesh[key])
                        if hit is not None:
                            pair=[k,key,hit]
                            break
                    if pair:n.append(pair)
                qs.append({'local_fold_deg':f,'first_strict_body_matches':n})
            curve.append({'station':i,'p':{x:p[x] for x in ('crank','table','jaw_left')},'fold_choices':qs})
            if i%6==0:
                print(span,i,'free', [x['local_fold_deg'] for x in qs if not x['first_strict_body_matches']],flush=True)
        rows[span]=curve
    out={'scope':'Native parked/sampled body clearances only. Fold angle is an independently varied degree of freedom not linked by the actual stock mechanism, no assembled hinge, pinch protection, cube, continuous motion, sequencing or load inferred. Blocked original V3 installed pose retained separately.','stages':rows}
    (P/'turntable-rocker-hinged-saddle-cv-checked.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
