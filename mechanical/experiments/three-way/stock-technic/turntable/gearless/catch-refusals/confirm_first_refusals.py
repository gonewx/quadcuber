#!/usr/bin/env python3
"""Assert auditable topology blockers. No models actuated, no physical claim."""
import importlib.util,json,math
from pathlib import Path
P=Path(__file__).resolve().parent
load=lambda f:json.loads((P/f).read_text())
s=importlib.util.spec_from_file_location('fold',P/'turntable-rocker-hinged-saddle.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f);r=f.r
D=load('turntable-rocker-hinged-saddle-cv-checked.json')['stages'];S=D['folded_lower_open'];K='safety-follow-leg-R--28';H='adaptor-X-PQ-L'
records=[(a['p']['jaw_left'],h) for a in S for C in a['fold_choices'] for h in C['first_strict_body_matches'] if h[0]==K and h[1]==H]
assert records and records[0][0]==5 and len([a for a in S if a['fold_choices'][0]['first_strict_body_matches']])==8
nodes=lambda degree:{p['id']:r.mesh(p) for p in f.geometry(5,degree)[0]}
Z=nodes(0);Pivs=[0,15,30,45,60,75,90]
assert all((nodes(a)[K]==Z[K]).all() for a in Pivs)
assert any((nodes(a)['safety-follow-shelf-R--28']!=Z['safety-follow-shelf-R--28']).any() for a in Pivs)
L=load('turntable-rocker-catch-ladder-cv-checked.json')['rows'];A=[a for a in L if not a['first_strict_part_intersection']]
assert len(L)==45 and len(A)==6 and set(a['xyz_mm'][2] for a in A)=={-56.0,56.0}
rail=r.native('32278.dat')@r.axes(r.X).T
lo,hi=r.bounds(rail)
assert abs(lo[2]+3.6)<1e-8 and abs(hi[2]-3.6)<1e-8
sep=min(abs(a['xyz_mm'][2])-hi[2] for a in A)-28*math.sqrt(3)
assert sep>3.9
print(json.dumps({'physicalAcceptance':False,'current_bottom_open_held_joint_hardware_release':False,'hinge_cannot_move_leg_with_APQ':[records[0][0],records[0][1],Pivs], 'positions':[len(L),len(L)-len(A),len(A)],'unmounted_native_32278_coefficient_centered_falling_cube_z_separation_mm':sep,'center_line_needed':'At every tested candidate height either edge is too far away for a centered 56 mm cube in any attitude.'},indent=2))
