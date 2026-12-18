"""An independent axle-and-collars alternative to the mismatched snap pins."""
from contextlib import redirect_stdout
import io,runpy,json,sys
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
    bridge=runpy.run_path(sys.argv[4])
geom=m['geom']; test=m['test']; rack=np.array(m['rack'])
del m['static']['z-guide-1-1'] # occupied intentionally by the coaxial native holes
axle=geom('3705.dat')*.4
collar=geom('32123a.dat')*.4
assert np.allclose([axle[:,0].min(),axle[:,0].max()],[-16,16])
spans=np.ptp(collar,axis=0)
assert spans[2] < min(spans[:2])
assert 3.5 < spans[2] < 4.1
radius=float(np.linalg.norm(collar[:,:2],axis=1).max())
assert 2.4 < radius < 4.5
# Receiver and guide mouths have R8 recess. At maximum radius the collar cannot fall through.
assert radius > 8*.4
def interval(v):return [round(float(v.min()),6),round(float(v.max()),6)]
rows=[]
for gy in (-46.,-45.9):
    nodes=bridge['rr'][str(gy)][1:3]
    left=-52.; right=gy+12
    mid=(left+right)/2
    for nd in nodes:
        z=nd['Z']; x=48
        col=[collar[:,[0,2,1]]+[x,e-collar[:,2].min(),z] for e in (right,left-spans[2])]
        span=[left-spans[2],right+spans[2]]
        shaft=axle[:,[1,0,2]]+[x,mid,z]
        alo,ahi=shaft.min(0),shaft.max(0)
        # Evaluate 43857 journals and both 6536 blocks directly for added collar.
        # Compare static envelopes for all inherited roots except intentional host.
        pack=[]
        for c in col:
            l,h=c.min(0),c.max(0)
            k,gap=test(l,h)
            rg=float(max((l-rack[1]).max(),(rack[0]-h).max()))
            js=[]
            for jr in (80,104):
                j=m['transformed'](np.pi,[56,gy,jr])
                js.append(float(max((l-j.max(0)).max(),(j.min(0)-h).max())))
            pack.append(dict(Y_interval=interval(c[:,1]),inherited_except_expected_seating_review=k,
                             nearest_inherited_envelope_gap_mm=round(gap,6),rack_envelope_gap_mm=round(rg,6),
                             nearest_journal_gap_mm=round(min(js),6)))
        # Before engagement the shaft tip may approach flush from the +Y or -Y exterior face.
        # Guard the free side with an AABB over the entire straight interval; host bore is intentional.
        entry=[]
        for sign in (-1,1):
            shift=(left-ahi[1]) if sign<0 else (right-alo[1])
            L=np.minimum(alo,alo+[0,shift,0]); H=np.maximum(ahi,ahi+[0,shift,0])
            k,clear=test(L,H)
            rg=max((L-rack[1]).max(),(rack[0]-H).max())
            entry.append(dict(direction=('from_below' if sign<0 else 'from_above'),
                              from_displacement_mm=round(float(shift),6),
                              inherited_clearance_mm=round(clear,6),closest_inherited=k,
                              rack_clearance_mm=round(float(rg),6)))
        extra=[span[0]-alo[1],ahi[1]-span[1]]
        assert min(extra)>2.8
        rows.append(dict(gear_Y_mm=gy,Z_mm=z,axle_Y_interval_mm=interval(shaft[:,1]),
                         protrusion_beyond_both_collars_mm=np.round(extra,6).tolist(),collars=pack,shaft_straight_entry_envelopes=entry))
# Evaluate why 3L could not retain the full collar bodies even if one could grip at partial insertion.
assert min(18+2*spans[2]-24,18.1+2*spans[2]-24)>1.
print(json.dumps(dict(axle='3705.dat',collars='32123a.dat x 2 per anchor',
  collar_radial_radius_mm=round(radius,6),collar_width_mm=round(float(spans[2]),6),anchors=rows,
  scope='Axial geometric containment only. Collars on a cross axle slide under force, so no positive locking or physical retention claim. Entry envelopes compare the bare shaft only; no collar assembly, antirotation, or strength test.'),indent=2))
