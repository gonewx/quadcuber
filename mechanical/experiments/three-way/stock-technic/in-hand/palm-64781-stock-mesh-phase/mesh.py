"""Native 3648b/64781 tooth polygons at the mid-width plane; discrete phase screen."""
import hashlib, json, sys
from pathlib import Path
from zipfile import ZipFile
import numpy as np

root=Path(sys.argv[1])/'mechanical'
def pinned(f,h):
    raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==h, f
    return raw.decode()
mpd=pinned(root/'inputs/baseline-machine-899.mpd','5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56').replace('\\','/')
f=root/'experiments/three-way/stock-technic/four-arm/axial/ldraw/64781.zip'
assert hashlib.sha256(f.read_bytes()).hexdigest()=='26dd0f05a5b9a4336833ec6796740137a5e3095da12435e9722889c7abec0ff7'
def body(s,p):
    return ('\n'+s).split('\n0 FILE '+p+'\n',1)[1].split('\n0 FILE ',1)[0]
def refs(s,p):
    return [np.array(t.split()[2:-1],dtype=float) for t in s.replace('\\','/').splitlines() if t.startswith('1 ') and t.endswith(' '+p)]
g=body(mpd,'s/3648s01.dat')
teeth=refs(g,'tooth24.dat')
assert len(teeth)==24
tp=body(mpd,'tooth24.dat')
assert '1 16 0 5.35 0 .8 0 0 0 -1 0 0 0 4.75 rect.dat' in tp
assert '4 16 1.75 2.8525 4.75 2.25 -.1475 4.75 2.25 -.1475 -4.75 1.75 2.8525 -4.75' in tp
p=np.array([[-2.25,-.1475],[-1.75,2.8525],[-.8,5.35],[.8,5.35],[1.75,2.8525],[2.25,-.1475]])
G=np.array([(p@t[3:].reshape(3,3)[:2,:2].T+t[:2])*.4 for t in teeth])
with ZipFile(f) as z:
    rr=z.read('parts/64781.dat').decode()
    m=refs(z.read('parts/s/64781s02.dat').decode(),'toothr.dat')
    assert len(m)==1
    t=z.read('p/toothr.dat').decode()
    assert '4 16 3 0 10 1 5 10 -1 5 10 -3 0 10' in t
q=np.array([[-3,0,0],[-1,5,0],[1,5,0],[3,0,0]])
def transform(q,t):
    return q@t[3:].reshape(3,3).T+t[:3]
rack=np.array([transform(transform(q,m[0]),r)[:,:2]*[.4,-.4] for r in refs(rr,'s/64781s02.dat')])
rack=rack[np.argsort(rack.mean(1)[:,0])]
centers=rack.mean(1)[:,0]
assert np.allclose(np.diff(centers),3.2) and len(rack)==22
rack[:, :, 0]-=centers[:,None]
assert np.allclose(rack,rack[0]) and np.allclose(sorted(set(np.round(rack[0,:,1],5))),[1,3])
# Derive a disk contained by the native ring's outer contour, using the side-face lines.
outer=g.split('0 Outer Cylinder',1)[1].split('0 Ring Surfaces',1)[0]
rect=refs(outer,'rect3.dat')
assert len(rect)==48, len(rect)
dist=[]
for r in rect:
    xy=r[:2]; v=r[3:].reshape(3,3)[:2,2]
    dist.append(abs(xy[0]*v[1]-xy[1]*v[0])/np.linalg.norm(v)*.4)
ring=min(dist)
assert 10.7 < ring < 10.82
# For the full 48 mm, pinion X56 is above rack web at X within its native tooth section.
# The rack base plane is at Y=-59; use two necessary, phase-independent conditions.
# Nonpositive ring clearance means the outer ring intersects the rack web; X56 is within the web at both ends.
tip=float(np.linalg.norm(G,axis=2).max())
def window(y):
    return dict(outer_ring_to_rack_web_mm=round(y-(-59)-ring,6),
                any_tooth_vertical_reach_mm=round(tip-(y-(-57)),6))
assert window(-50)['outer_ring_to_rack_web_mm'] < -1 and window(-46)['outer_ring_to_rack_web_mm']>2

# Exact convex SAT on native tooth sections, sampling uniform transmission through one tooth period.
# Bracket a candidate phase, NOT proof of continuous collision clearance or load transfer.
R=rack[0].copy(); R[:,1]+=-60
phase=np.linspace(0,3.2,161,endpoint=False)
ts=np.linspace(0,1,81)
def norm(P):
    E=np.roll(P,-1,axis=-2)-P
    return np.stack((-E[...,1],E[...,0]),axis=-1)/np.linalg.norm(E,axis=-1,keepdims=True)
def scan(y):
    gap=np.full(len(phase),np.inf)
    worst_t=np.zeros(len(phase))
    for T in ts:
        A=T*np.pi/12
        GG=G@[[np.cos(A),np.sin(A)],[-np.sin(A),np.cos(A)]]+[0,y]
        GG=GG[GG[:,:,1].min(1)<-56.9]
        if not len(GG): continue
        # At all stroke positions, rack X limits include the compared nearby teeth.
        # At most k=-3..+2 can enter the rolling contact zone.
        RR=np.broadcast_to(R,(len(phase),6,4,2)).copy()
        RR[:,:,:,0]+=((np.arange(-3,3)*3.2)[None,:]+phase[:,None]+T*3.2)[:,:,None]
        GN=norm(GG); RN=norm(R)
        axis=np.concatenate((GN,np.broadcast_to(RN,(len(GG),4,2))),axis=1)
        gproj=np.einsum('gae,gpe->gap',axis,GG)
        rproj=np.einsum('gae,fkpe->fkgap',axis,RR)
        sep=np.maximum(rproj.min(-1)-gproj.max(-1),gproj.min(-1)-rproj.max(-1)).max(-1).min((1,2))
        smaller=sep<gap
        gap=np.minimum(sep,gap)
        worst_t[smaller]=T
    i=int(np.argmax(gap))
    return dict(axis_Y_mm=y,**window(y),
                best_sampled_min_tooth_SAT_separation_mm=round(float(gap[i]),6),
                phase_mm=round(float(phase[i]),6),worst_step_fraction=float(worst_t[i]),
                sampled_phase_count_nonpenetrating=int((gap>=0).sum()))

def full(y, initial_rotation):
    ts=np.linspace(0,48,1201)
    least=(1.,None)
    for x in ts:
        angle=(x+initial_rotation)*np.pi/38.4
        GG=G@[[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]]+[56,y]
        GG=GG[GG[:,:,1].min(1)<-56.9]
        local=centers+28+x
        avail=local[abs(local-56)<15]
        RR=R[None,:,:]+np.stack([avail,np.zeros(len(avail))],axis=-1)[:,None,:]
        axis=np.concatenate([norm(GG),np.broadcast_to(norm(R),(len(GG),4,2))],axis=1)
        gp=np.einsum('gae,gve->gav',axis,GG)
        rp=np.einsum('gae,kve->kgav',axis,RR)
        sep=np.maximum(rp.min(-1)-gp.max(-1),gp.min(-1)-rp.max(-1)).max(-1).min()
        least=min(least,(float(sep),float(x)))
    # Keep the separating axis fixed at each sample. Both rigid shapes together
    # move no more than this in any projection to the closest sample.
    bound=(1+tip*np.pi/38.4)*float(ts[1])/2
    assert bound<.1 and tip+1.2+bound<15
    return dict(samples=len(ts),initial_angle_deg=initial_rotation*360/76.8,
                minimum_sampled_SAT_gap_mm=round(least[0],6),at_travel_mm=least[1],
                unsampled_motion_bound_mm=round(bound,6),
                lower_bound_tooth_polygon_separation_mm=round(least[0]-bound,6))
# At X56, native rack center nearest to gear at zero sits at relative X=-0.8 mm.
# Rotate the gear to make the relative rack phase ~1.60 mm modulo 3.2.
ach=[scan(y) for y in (-47,-46.75,-46.5,-46.25,-46,-45.75,-45.5,-45.25,-45)]
print(json.dumps(dict(section='Native extruded tooth polygons; Z midpoint, original parts, no contact/force claim.',
    ring_inscribed_mm=round(ring,6),maximum_tip_radius_mm=round(tip,6),
    rack_tooth_X_center_endpoints_at_zero_mm=[round(28+float(centers[0]),6),round(28+float(centers[-1]),6)],
    rack_tip_and_web_Y_mm=[-57,-59],original_remote_y_minus50_web_plane_test=window(-50),
    engagement_note='Positive minimum tooth separation does not demonstrate working contact; larger offsets can result in lost drive.',
    positive_travel_48mm_rotation_deg=225,phase_steps=len(phase),tooth_period_sample_count=len(ts),
    sampled=ach, full_real_endpoints=full(-46,0.8)),indent=2))
