"""One real same-axle outboard NEW follower, primary held for packaging only."""
import math,sys,json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np
H=Path(__file__).resolve().parent
import port
L=port.L;Q=L.Q;A=L.A
Y,X,W=L.Y,L.X,L.W
src=H/'ldraw'/'50451.zip'
with ZipFile(src) as z:
    for n in z.namelist():
        k=n.split('/',1)[1]
        if k not in A.C.files or k=='50451.dat':
            A.C.files[k]=z.read(n).decode('utf-8-sig').splitlines()
FRONT=math.degrees(L.angle(32,24))
PHASE=math.degrees(L.angle(L.chain(1)['a'],24))
END=math.degrees(L.angle(L.chain(1)['a']+L.J,24))
R=32.
def point(t):
    u=math.radians(t);d=np.array([math.cos(u),-math.sin(u),0.]);P=np.array([-32.,-8.,-56.])
    return P,d,P+R*d
# Match actual 0 degree stock keyed quadrature to the old radius, not ideal horizontal tangent.
YM=.5*(point(FRONT)[2][1]+point(END)[2][1])
def pieces(t):
    # Deliberately retain the connected primary R24 geometry, including its hard-stop collision.
    rows=L.old(t,24)
    source=next(p for p in rows if p['id']=='common-rotating-hand-crank-shaft')
    source['part']='50451.dat';source['id']='aux-50451-replaces-old-3708-same-axis'
    p,d,k=point(t)
    ax=A.R(W,X,Y)
    keyed=A.R(W,d,np.cross(W,d))
    source['rot']=keyed.tolist()
    rows.extend([L.put(11478,'aux-11478-radius-32',p+16*d,Q.SD.line_axes(d),color=14),
                 L.put(4519,'aux-pin-to-slot',k+[0,0,-8],keyed,color=0),
                 L.put(41665,'aux-free-41665-slot-unmounted',(k[0],YM-4.,-68.),ax,color=4)])
    return rows
def pair(a,b):
    return a.startswith('aux-') or b.startswith('aux-')
def allowed(h):
    # Intended original snap bearing/keyed holes only: the next slab includes the true round slot and is not waived.
    p,q=h['pair']
    if 'aux-50451-replaces-old-3708-same-axis' in (p,q):
        o= q if p.startswith('aux-50451') else p
        return o.startswith(('twin-hand-crank-','outer-manual-crank-handle','aux-11478-radius-32','pivot-shaft-retainer-','pivot-mount-6536-','pivot-mount-4mm-spacer-','pivot-mount-8mm-spacer-','pivot-aft-bearing-rail-','pivot-mount-tail-retainer-'))
    return set((p,q))=={'aux-11478-radius-32','aux-pin-to-slot'}
def main():
    e=[]
    for t in np.linspace(FRONT,END,9):
        rows=pieces(t);hits=L.scan(rows,pair);bad=[h for h in hits if not allowed(h)]
        stop=L.scan(rows,lambda a,b:'stop-insert' in a+b and 'moving-round-through-hole' in a+b)
        e.append(dict(theta=t,aux_pin_xyz_mm=point(t)[2].tolist(),aux_nonmating=bad,
                      unchanged_R24_overtravel_hard=stop))
        print(t,len(bad),bad[:2],len(stop),flush=True)
    for t,n in ((FRONT,'at-stop'),(END,'REJECTED-past-stop')):
        Q.C.mpd(pieces(t),H/f'outboard-auxiliary-{n}.mpd')
    x0=point(FRONT)[2];xp=point(PHASE)[2];x1=point(END)[2]
    lash=2*(6.364*.4-2.4);need=L.chain(1)['a']-32
    data=dict(status='HOLD; real axial auxiliary arrangement, guide/unloading/handoff not implemented',
              source_archive_sha256=sha256(src.read_bytes()).hexdigest(),
              main_shaft_XYW_mm=[-32,-8,0],same_unchanged_index_as_R24_deg=0.,
              new_crank_W_mm=-56,free_follower_W_mm=-68,
              old_hard_stop_effectively_available_after_front_mm=0.,
              isolated_aux_projection_phase_mm=xp[0]-x0[0],isolated_aux_projection_phase_plus_clamp_mm=x1[0]-x0[0],
              one_reverse_ideal_slot_loss_mm=lash,
              residual_phase_mm=xp[0]-x0[0]-lash-need,residual_phase_plus_clamp_mm=x1[0]-x0[0]-lash-need-L.J,
              true_slot_center_span_Y_mm=[YM-4.,YM+4.],true_pin_Y_bounds_mm=sorted((x0[1],x1[1])),witnesses=e)
    (H/'outboard-aux-audit.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
