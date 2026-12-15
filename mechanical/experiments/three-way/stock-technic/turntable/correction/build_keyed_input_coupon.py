#!/usr/bin/env python3
"""Native same-axis and real 8mm torque-arm coupon: a cross axle through a round beam does not drive it."""
import json
import numpy as np
from itertools import combinations
from native_check import bounds,crossing
import build_right_guide_adapter as a
b=a.b;d=b.d
q_body=b.b.qmul(d.rot('z',-90),d.rot('x',180))
q_link=d.rot('z',-90)

def layout(which):
    a.build()
    nodes={}
    def add(k,p,xyz,q=d.I,col=71):
        nodes[k]={'id':k,'partId':str(p),'parent':'frame','meshId':str(p)+'.dat','position':list(xyz),'quaternion':q,'includeInBom':True,'color':col}
    add('A-shaft',50450,(0,0,0))
    add('A-keyed-and-offset-factory',60483,(55,0,0),q_body,4)
    add('A-transmit-offset-round',2780,(59,0,8),d.I,0)
    for x in (49,69):
        add(f'A-retainer-{x}','32123a',(x,0,0),d.rot('y',90),0)
    if which=='legacy-7L':
        add('crank-7L',32524,(63,0,24),q_link,4)
    else:
        for x in (61,65):
            add(f'crank-twin-6L-{x}',32063,(x,0,20),q_link,4)
    return nodes

def audit(nodes):
    R=np.array(d.mat(q_body))
    key_bore=np.array(nodes['A-keyed-and-offset-factory']['position'])
    offset=key_bore+R@[0,0,-8] # r¹ defining 60483's native keyed + round holes
    assert np.allclose(offset,[55,0,8])
    assert np.allclose(abs(R[:,1]),[1,0,0])
    for k,n in nodes.items():
        if not k.startswith('crank-'):continue
        assert np.allclose(abs(np.array(d.mat(n['quaternion']))[:,1]),[1,0,0])
    named={k:b.mv({**n,'parent':None},nodes) for k,n in nodes.items()}
    refs={}; bad={}
    for i,j in combinations(named,2):
        p=crossing(named[i],named[j])
        if p is None:continue
        if 'A-shaft' in (i,j) and p[1]**2+p[2]**2<3.4**2:
            refs[i+' + '+j]=p
        elif 'A-transmit-offset-round' in (i,j) and p[1]**2+(p[2]-8)**2<3.4**2:
            refs[i+' + '+j]=p
        else:bad[i+' + '+j]=p
    return {'native_key_part':'60483 as manufacturer-drawn cross bore plus round peg bore',
            'shaft_axis':'X','keyed_centre_mm':key_bore.tolist(),'offset_pin_centre_mm':[59,0,8],
            'native_torque_lever_mm':8.0,'limits':'This isolated coupon cannot release EV3 output mount, structural chassis, gear torque, duty or shaft non-slip.',
            'hard_crossings_mm':bad,'expected_nominal_interface_witness_mm':refs,'physicalAcceptance':False}

def main():
    out={}
    for v in ('legacy-7L','alternative-twin-6L'):
        nd=layout(v);out[v]=audit(nd)
        n=[{'id':'frame','parent':None,'position':[0,0,0],'quaternion':d.I},*nd.values()]
        b.b.write_mpd(n,[],b.ac.RAW,b.here/f'keyed-A-input-{v}.mpd',{})
    (b.here/'keyed-A-input-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out,flush=True)
    assert not any(v['hard_crossings_mm'] for v in out.values())
if __name__=='__main__':main()
