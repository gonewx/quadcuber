"""Separate front-stop refit for S1-G24 R2; rear zero-proud pins unchanged.

Original 99008 molded sleeve is positively trapped between two true
cross bores, with an 8 mm round stock bridge between. Tests an initial
third-hole brace and a real staggered 6536 brace. Not R2 replacement approval.
"""
import argparse
from pathlib import Path
import numpy as np
import s1_g24_r2 as G
import s1_g24_p1_port as P
from s1_g24_r2_contact import face
from r3_pin_local import strict,section,radial
from bare_s1_full import save_atomic
from s1_3749_32054_isolation import nearby,local
from s1_g24_r2_solid_axes import NativeSolid,solid_witness
H=G.H
def setup(base):
    G.ready(base)
    P.REQ={'99008.dat'}
    P.vendor(base)
def geom(arm,s,phi,v):
    b,new=G.local_body(arm,s,phi,'inner-splice',s==16.)
    merged=[]
    for i,n,t in b+new:
        if any(f in i for f in ('G24-front-U36-low-two-hole-stop','G24-front-low-2780')):continue
        if v=='third-bolt' and 'common-centred-riser-pin-48-' in i and i.endswith('--16'):continue
        if v=='offset-6536' and ('dock-side-15100-front-' in i or ('dock-side-through-pin-front-' in i and i.endswith('-upper'))):continue
        merged.append((i,n,t))
    q=[]
    def add(i,n,p,r=np.eye(3)):
        q.append((arm+'-G24-FR1-'+i,n+'.dat',G.part(G.C,n,p,r)))
    A=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
    for sg,side in [(-1,'N'),(1,'P')]:
        w=24.*sg
        toward=np.diag([-sg,1.,-sg])
        away=np.diag([sg,1.,sg])
        add('inner-keyed-U36-stop-'+side,'60483',[40.,-16.,w],A@toward)
        # The native full-round sleeve is U44..52. True crossed
        # bores outside the sleeve forbid translation either way.
        add('positive-99008-sleeve-'+side,'99008',[44.,-16.,w])
        if v=='third-bolt':
            add('forward-key-support-'+side,'60483',[56.,-16.,w],A@away)
            add('forward-third-hole-6558-'+side,'6558',[48.,-16.,32.*sg])
        else:
            add('forward-key-support-'+side,'6536',[56.,-16.,w])
            W=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
            add('side-second-hole-2780-'+side,'2780',[56.,-8.,20.*sg],W)
    return merged,q

def typed(x,y):
    for a,b in [(x,y),(y,x)]:
       p=lambda t:'FR1-'+t in a
       g=lambda t:'FR1-'+t in b
       if p('positive-99008-sleeve-') and (g('inner-keyed-U36-stop-') or g('forward-key-support-') or b.endswith('dock-lower-fixed-bridge-48')):
            return 'actual crossed seat/sleeve/round seat stack'
       if p('forward-third-hole-6558-') and (g('forward-key-support-') or 'common-centred-vertical-riser-48-' in b or b.endswith('dock-lower-fixed-bridge-48')):
            return 'original forward W32 U-round holes plus added same-axis through-clamp'
       if p('side-second-hole-2780-') and (g('forward-key-support-') or 'dock-side-5L-riser-front-' in b):
            return 'actual W round at V−8 replacing native V−16 upper pin'
    return None

def stand(merged,rig,side,arm):
    Q={i:(n,t) for i,n,t in merged+rig}
    a=Q[arm+'-G24-FR1-inner-keyed-U36-stop-'+side][1]
    shaft=Q[arm+'-G24-FR1-positive-99008-sleeve-'+side][1]
    b=Q[arm+'-G24-FR1-forward-key-support-'+side][1]
    moving=Q[arm+'-lower-moving-round-crossbar'][1]
    raw=Q[arm+'-moving-dock-seat-guiding-axle-'+side][1]
    w=24. if side=='P' else -24.
    # Radius of the stock interposed sleeve and inner noncircle
    # lower bounds of both genuine keyed stop faces (exact centerline).
    degrees=np.radians(np.arange(.5,360.,.5))
    z=G.C.mesh('99008.dat')*.4
    circle=radial(section(shaft,48.,-16.,w),degrees)[1]
    holes=[]
    for t,x in [(a,42.),(b,54.)]:
       cr,ou=radial(section(t,x,-16.,w),degrees)
       holes.append(dict(U_probe_mm=x,sleeve_cannot_through_key_radial_overlap_max_mm=float(np.max(circle-cr))))
    # For old moving latch stem look for underlying axial shape end wake:
    # at exact U=36 both reach the face, but cover ring/open hole displaced
    # natively. Thin moving pin may enter open round mouth in overshoot.
    pcs=face(raw,a,36.)
    h=[]
    for dx in [0.,.1,.2,.4,.8]:
       r=raw+[dx,0.,0.]
       S=strict(r,a)
       h.append(dict(deliberate_dx_mm=dx,strict_native_hit=S))
    return dict(side=side,at_extended_stop_physical_posts=dict(native_beam_face=face(a,moving,36.),
        old_moving_pin_has_no_closed_end_around_w16_candidate=pcs,U_overdrive_diagnostics=h),
        true_positive_sleeve_behind=face(shaft,a,44.),true_positive_sleeve_forward=face(shaft,b,52.),
        nominal_shaft_axis_raw_U_range_mm=[float(z[...,0].min()+44.),float(z[...,0].max()+44.)],
        measured_front_and_rear_key_bore_gap_profiles=holes)

def audit(out,base,arms='R',var=('third-bolt','offset-6536')):
    setup(base)
    proof=dict(scope=__doc__,no_release=True,source=G.REF,new_asset=P.CFILE,
               rear_same_as_R2_no_positive_margin_still_access_block=True,variants={})
    for v in var:
      proof['variants'][v]={}
      for arm in arms:
        foo=[]
        for s,p in [(16.,0.),(16.,45.),(16.,-45.),(0.,0.),(0.,90.),(0.,-90.),(8.,90.)]:
            m,q=geom(arm,s,p,v)
            bad=[];expected=[]
            for z in nearby(q,m+q):
                a,b=z['parts']
                if a==b:continue
                t=typed(a,b)
                (expected if t else bad).append(dict(**z,typed_mate=t))
            external=local(G.C,[row for row in G.RAW if not row[0].startswith(arm+'-')]+G.TRAY,arm)
            ext=nearby(q,external)
            r=dict(s=s,phi=p,unmatched_internal=bad,external_hard=ext,recognized_bores=expected)
            if s==16. and p==0.:r['extended_native_stop_witnesses']=[stand(m,q,side,arm) for side in 'NP']
            foo.append(r);proof['variants'][v][arm]=foo;save_atomic(out,proof)
            print(v,arm,s,p,'unplanned',[(i['parts']) for i in bad[:12]],'ext',[x['parts'] for x in ext[:6]],flush=True)
    return proof

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE);p.add_argument('--arms',default='R')
    p.add_argument('--variant',nargs='+',default=['third-bolt','offset-6536'])
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-r2-front-independent-stop.json')
    a=p.parse_args();audit(a.output,a.base,a.arms,a.variant)

