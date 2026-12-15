"""Independent physical-datum witness at both true R24 stop faces."""
import copy,json,math
from pathlib import Path
import numpy as np
import reserve as S
H=Path(__file__).resolve().parent
L,A,Q=S.L,S.A,S.Q
LEFT='8mm-stop-insert--1';RIGHT='8mm-stop-insert-1';ARM='moving-round-through-hole-crossbar'
def cross(u,v):return u[0]*v[1]-u[1]*v[0]
def polygon_area(a):
    return .5*sum(cross(p,q) for p,q in zip(a,a[1:]+a[:1]))
def clip(subject,tri):
    out=list(subject); b=list(tri)
    if polygon_area(b)<0:b=b[::-1]
    for p,q in zip(b,b[1:]+b[:1]):
        prev=out
        if not prev:return []
        out=[];v=q-p
        for a,c in zip(prev[-1:]+prev[:-1],prev):
            da,dc=cross(v,a-p),cross(v,c-p)
            if ((da>=-1e-10)!=(dc>=-1e-10)):out.append(a+(c-a)*(da/(da-dc)))
            if dc>=-1e-10:out.append(c)
    return out
def touching(moving,stop):
    a=moving[np.all(np.abs(moving[:,:,0]-36.)<1e-6,axis=1)][:,:,1:]
    b=stop[np.all(np.abs(stop[:,:,0]-36.)<1e-6,axis=1)][:,:,1:]
    pp=[]
    for i in a:
        for j in b:
            p=clip(i,j)
            if p and abs(polygon_area(p))>1e-8:pp.append(np.asarray(p))
    x=np.concatenate(pp);w=sum(abs(polygon_area(list(i))) for i in pp)
    return dict(common_face_YW_domain_mm=[x.min(0).tolist(),x.max(0).tolist()],area_mm2=w,
                diagnostic_patch_vertices_YW_mm=x.round(8).tolist())
def main():
    rows=L.old(math.degrees(L.angle(32,24)),24)
    pp={p['id']:p for p in rows}
    world={k:A.world(pp[k]) for k in (ARM,LEFT,RIGHT)}
    cc={k:touching(world[ARM],world[k]) for k in (LEFT,RIGHT)}
    probes=[]
    # Exact X projection of the two nominal native contact patches under modeled ± yaw.
    # No assumption about response of real structure bearing on the first patch.
    for a in (0.,.1,-.1,.2,-.2,.5,-.5,1.,-1.):
        t=math.radians(a);u={}
        for k,d in cc.items():
            w=np.array(d['diagnostic_patch_vertices_YW_mm'])[:,1]
            u[k]=float(max(4*math.cos(t)+w*math.sin(t)))
        first=max(u,key=u.get);second=min(u,key=u.get)
        probes.append(dict(zero_contact_reference_angle_deg=a,earliest_hit_side=first,
            opposite_patch_geometric_shortfall_mm=u[first]-u[second],
            note='Projected rigid nominal patch at instant first supported patch touches, not full yaw route or manufacturer tolerance.'))
    d=dict(status='HOLD; one active stop does not independently prove both front faces seated',
           X_plane_mm=36.,hardware_contact_patches=cc,yaw_witnesses=probes,
           left_or_right_relative_signed_preload_force_N=None,no_current_detector=True)
    (H/'front-contact-witness.json').write_text(json.dumps(d,indent=2)+'\n')
    print([(k,v['area_mm2'],v['common_face_YW_domain_mm']) for k,v in cc.items()])
    print([(r['zero_contact_reference_angle_deg'],r['opposite_patch_geometric_shortfall_mm']) for r in probes])
if __name__=='__main__':main()
