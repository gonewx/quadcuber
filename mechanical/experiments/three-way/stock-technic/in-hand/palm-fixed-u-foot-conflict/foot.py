"""Keep the local rear cap and the pre-existing base-joint error as independent claims."""
import io,sys,runpy,json
import numpy as np
from contextlib import redirect_stdout
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
E=m['E']; A=m['A']; pool=m['pool']; raw=m['raw']; q=m['q']; stage=m['stage']; cross=m['cross']; cache=m['cache']; against=m['against']; bb=m['bb']
root='wrist-foot48--48'; old=q[root]; col=q['wrist-column48--48']
L=raw('32526.dat')*.4@np.array([E[0],-E[2],E[1]])+[56.,-112.,-40.]
P0=raw('2780.dat')*.4@A@np.array([E[2],E[1],-E[0]])
K=stage.copy()
def pt(v):return None if v is None else np.asarray(v).round(6).tolist()
install=[]
for key,g,exclude in [('L_32526',L,set())]+[(f'lock{i}',P0+[56.,y,-44.],{root,'L_32526'}) for i,y in enumerate((-80.,-88.))]:
    O=cache({n:g0 for n,g0 in K.items() if n not in exclude})
    hit=next(([float(t),{k:pt(v) for k,v in w.items()}] for t in np.arange(24.,-.001,-.125) if (w:=against(g+t*E[2],O))),None)
    install.append(dict(part=key,first_nonmate=hit))
    K[key]=g
G=pool['outer_24316_Y'];rail=pool['rail_A']; Hs=pool['under_43857']
stops=[]
for s,H in [(-1,L),(1,Hs)]:
    for t in np.arange(0,14.001,.025):
        moved=G+t*s*E[1]
        W=cross(moved,H)
        if W is not None:
            stops.append(dict(direction=s,first_sample_mm=round(float(t),6),point_mm=pt(W),
                still_in_rail_length_projection_mm=round(min(bb(moved)[1,1],bb(rail)[1,1])-max(bb(moved)[0,1],bb(rail)[0,1]),6)))
            break
old_base=[]
for s in ('upper','lower'):
    F=q[f'foot-pin-{s}48--48']
    old_base.append(dict(legacy_pin=s,penetration_old_foot=pt(cross(F,old)),penetration_old_column=pt(cross(F,col))))
hard=pt(cross(old,q['wrist-x-beam-1']))
assert all(x['first_nonmate'] is None for x in install)
assert len(stops)==2 and stops[0]['first_sample_mm']==3.625 and stops[1]['first_sample_mm']==.825
assert hard and all(x['penetration_old_foot'] and x['penetration_old_column'] for x in old_base)
print(json.dumps(dict(scope='Fixed palm U only; production hold. The original CAD base is not the user physical machine.',
    same_48_park_and_four_columns=True,new_L_nominal_installations=install,nominal_output_pin_simulated_stops=stops,
    original_pin_hits_before_loading=old_base,original_foot_to_original_beam_crossing_mm=hard,
    independent_case_to_static_return_certified=False),indent=2))
