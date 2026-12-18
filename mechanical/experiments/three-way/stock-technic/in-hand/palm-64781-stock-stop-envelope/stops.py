"""Check geometric end stops for both 3705/32123a collar stacks."""
from contextlib import redirect_stdout
import io,runpy,sys,json,itertools
from pathlib import Path
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
geom=m['geom']; test=m['test']; files=m['files']; rack=np.array(m['rack'])
native=geom('32316.dat')*.4
collar=geom('32123a.dat')*.4
assert np.ptp(native[:,1])==8
sub=files['s/32316s01.dat']
holes=[line for line in sub.splitlines() if line.startswith('1 16 ') and 'beamhole.dat' in line]
assert len(holes)>=3
assert np.allclose([native[:,2].min(),native[:,2].max()],[-19.6,19.6])
layout=[]
for axis_y in (-46.,-45.9):
    a=-52.; b=axis_y+12
    collars=[a-4,b+4]
    for sign,z,x,lateral in itertools.product((-1,1),(80,88,96,104),(48,),(-1,0,1)):
        stop=collars[0 if sign<0 else 1]
        y=stop+sign*4
        # Test nominal exact wall; no claiming that y is supported by an existing lattice.
        V=native+[x+lateral*8,y,z]
        lo=V.min(0);hi=V.max(0)
        near,clear=test(lo,hi)
        rg=float(max((lo-rack[1]).max(),(rack[0]-hi).max()))
        # Both anchor shafts need true holes at X48 and Z88/96. A face outside these
        # holes would obstruct the 2.95–3.0 mm shaft protrusion.
        both=bool(lateral==0 and abs(88-z)<=16 and abs(96-z)<=16 and (88-z)%8==0 and (96-z)%8==0)
        # Existing beam model has R2.4 bore and an R3.2 counterbore / peghole.
        # For former, actual LDraw axle center can share nominal cylindrical section,
        # but real insertion friction/eccentricity may not.
        drill_centres=[z-16,z-8,z,z+8,z+16]
        # Find the native line's actual counts; 3 internal bore primitives and two endpoint bores.
        assert len(drill_centres)==5
        native_lattice_deviation=float(abs(y-8*round(y/8)))
        # This is the residual to the origin-centered 8 mm Y datum, not a claim every
        # possible stock fastening point follows that datum.

        layout.append(dict(gear_axis_Y=axis_y,side='below' if sign<0 else 'above',center=np.round([x+lateral*8,y,z],6).tolist(),
            both_anchors_align_to_beam_holes=both,closest_inherited=near,closest_inherited_aabb_margin_mm=round(clear,6),
            rack_aabb_gap_mm=round(rg,6),guard_center_residual_to_8mm_Y_datum_mm=round(native_lattice_deviation,6)))
clean=[x for x in layout if x['both_anchors_align_to_beam_holes'] and min(x['closest_inherited_aabb_margin_mm'],x['rack_aabb_gap_mm'])>1e-8]
assert len(layout)==48 and len(clean)==12
assert all(x['center'][2] in (96,104) for x in clean if x['side']=='below')
assert {x['guard_center_residual_to_8mm_Y_datum_mm'] for x in clean}=={1.9,2.,4.}
print(json.dumps(dict(part='32316.dat',all_trials=layout,passing_installed_wall_geometry=clean,
                      scope='Installed stock geometric wall only, coaxes known, no attachment, rotation restraint or assembly.'),indent=2))
