"""Independent keyed-phase, native axle engagement and signed cap surface witnesses."""
import importlib.util, json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
def load_as(n,path):
    s=importlib.util.spec_from_file_location(n,P/path);a=importlib.util.module_from_spec(s);s.loader.exec_module(a);return a
integ=load_as('integ','turntable-rocker-integrated-low.py')
ax=load_as('axial','turntable-rocker-crosshead-audit.py')
r=integ.r
def check(q):
    F={a['id']:a for a in integ.layout(q,2)[0]}
    head=F['mounted-full-crank-axle'];pin=F['crosshead-captured-pin']
    pos=np.asarray(head['xyz_mm']);roll=abs(float(np.dot(head['rot']@r.Y,pin['rot']@r.X)))
    assert abs(pos[0]-pin['xyz_mm'][0])<1e-12 and abs(pos[2]-pin['xyz_mm'][2])<1e-12
    assert roll>0.999999
    g={k:r.mesh(F[k]) for k in ('mounted-full-crank-axle','mounted-7L-real-bearing-beam','crosshead-cap-over-station','crank-R','crank-L')}
    low,high=(r.bounds(g[k]) for k in ('mounted-7L-real-bearing-beam','crosshead-cap-over-station'))
    top=float(low[1][1]);ceil=float(high[0][1])
    witnesses=[]
    for radius in (2.8,3.,3.2,3.4,3.5):
        for t in np.linspace(0,2*np.pi,81,endpoint=False):
            a=np.array([radius*np.cos(t),-44.+radius*np.sin(t)])
            zz=[ax.ray_y(g[k],a) for k in ('mounted-full-crank-axle','mounted-7L-real-bearing-beam','crosshead-cap-over-station')]
            yy=[y for y in zz[0] if top-.01<y<ceil+.01]
            if len(zz[1]) and len(zz[2]) and len(yy):
                witnesses.append((float(min(yy)-zz[1].max()),float(zz[2].min()-max(yy)),a.tolist()))
    dn=min(witnesses,key=lambda x:x[0]);up=min(witnesses,key=lambda x:x[1])
    section=[]
    for k in ('crank-R','crank-L'):
        a,b=r.bounds(g[k]);u,v=r.bounds(g['mounted-full-crank-axle'])
        assert max(a[1],u[1])<min(b[1],v[1])
        section.append({'id':k,'nominal_gross_y_overlap_mm':round(min(b[1],v[1])-max(a[1],u[1]),6),
             'worst_allowed_up_y_gross_overlap_mm':round(min(b[1],v[1]+up[1])-max(a[1],u[1]+up[1]),6)})
    return {'jaw_mm':q,'crosspin_head_axis_abs_dot':roll,'cap_up_first_contact_at_most_mm':round(up[1],6),
            'cap_down_first_contact_at_most_mm':round(dn[0],6),'number_of_same_projection_rays':len(witnesses),
            'capture_face_witness_xz':{'up':up[2],'down':dn[2]}, 'key_engagement_gross_only':section}
if __name__=='__main__':
    data=[]
    for q in (0,.5,1,2,4,6,8,10,11,11.5,12):
        a=check(q);data.append(a);print(q,a['cap_up_first_contact_at_most_mm'],a['key_engagement_gross_only'],flush=True)
    scope='HOLD no strength or tolerance claims. Upper bound on first nominal stock stop from sampled native face rays each sign. Key gross axial projection is not a guaranteed load-bearing contact or measured preload; end bevel and manufacturing play can reduce effective engagement. Entire shaft and crosspin are indexed to the same actual crank phase.'
    (P/'turntable-rocker-short-key-capture.json').write_text(json.dumps({'scope':scope,'observations':data},indent=2)+'\n')
