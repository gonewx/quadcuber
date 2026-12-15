"""Rear exact triangle, two rigid 5x7 towers, separate journal. Nominal only."""
import argparse,importlib.util,json,math
from itertools import combinations,product
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('tri',P/'turntable-rocker-triangle.py')
tri=importlib.util.module_from_spec(s);s.loader.exec_module(tri)
r=tri.r;X,Y,Z=r.X,r.Y,r.Z
def layout(q):
    a,fit=tri.layout(q,-76.)
    a += [k for k in r.model(q,'v3') if k['id']!='common-keyed-crank-axle']
    yt=16.+math.sqrt(455.)+8.
    def put(id,n,c,R,col=72):
        a.append(dict(id=id,part=str(n)+'.dat',xyz_mm=np.array(c),rot=np.array(R),color=col))
    def mate(a,b):fit.add(frozenset((a,b)))
    az=np.column_stack((Z,Y,-X))
    ring_into_rear=np.column_stack((-Z,-X,Y))
    wall=np.column_stack((Y,Z,X))
    for tag,sg in (('L',-1),('R',1)):
        w='closure-wall-'+tag
        put(w,64179,(32*sg,yt+24,-68),wall,72)
        for x in (16.*sg,24.*sg):
            plug=f'closure-wall-lower-port-{tag}-{x:g}'
            pin=f'closure-wall-lower-pin-{tag}-{x:g}'
            put(plug,15100,(x,yt+8,-76),r.PIN_NEG_Y,0)
            put(pin,2780,(x,yt+8,-72),az,0)
            for a0,b0 in ((plug,'triangle-index-top'),(pin,plug),(pin,w)):mate(a0,b0)
        for x in (16.*sg,24.*sg):
            plug=f'closure-top-port-{tag}-{x:g}'
            pin=f'closure-top-frame-pin-{tag}-{x:g}'
            put(plug,15100,(x,yt+40,-60),ring_into_rear,0)
            is_tie=abs(x)>20
            if is_tie:
                put(pin,6558,(x,yt+48,-60),r.PIN_Y,0)
                mate(pin,'closure-drop-'+tag)
            else:
                put(pin,2780,(x,yt+44,-60),r.PIN_Y,0)
            for a0,b0 in ((plug,w),(pin,plug),(pin,'closure-front-reaction-rail')):mate(a0,b0)
        link='closure-drop-'+tag
        put(link,32316,(24*sg,yt+56,-52),r.axes(Z),72)
        for z,j in ((-44.,'closure-journal'),):
            connector=f'closure-tie-pin-{tag}-{z:g}'
            # Adjacent beams at Y+48, +56 respectively stack directly; journal is at Y+64.
            y=yt+60.
            put(connector,2780,(24*sg,y,z),r.PIN_Y,0)
            mate(connector,j);mate(connector,link)
    put('closure-front-reaction-rail',40490,(0,yt+48,-60),r.axes(X),72)
    put('closure-journal',32524,(0,yt+64,-44),r.axes(X),72)
    # Sleeve position preserves the lower crank z and rotates on stock beam round bore.
    put('closure-8L-drive-axle',3707,(0,92,-44),r.phase(q)@r.PIN_Y,0)
    for n in ('crank-L','crank-R','closure-journal'):mate('closure-8L-drive-axle',n)
    return a,fit

def export(q,path):
    base=r.assembly()
    nodes={k:base[k] for k in ('frame','center-y','center-z','coupler','guide-fixed-long-43','left:guide-fixed-long-43')}
    for k,m in (('rack-yoke--44',1),('left:rack-yoke--44',-1)):
        a=base[k].copy();a['parent']='coupler'
        a['position']=[a['position'][0]+m*q,*a['position'][1:]]
        nodes[k]=a
    for v in layout(q)[0]:
        n=v['id'];nodes[n]=dict(id=n,parent='coupler',meshId=v['part'],partId=v['part'].removesuffix('.dat'),
             position=v['xyz_mm'].tolist(),color=v['color'],includeInBom=True,
             quaternion=Rotation.from_matrix(v['rot']@r.CV).as_quat().tolist())
    r.B.b.write_mpd(list(nodes.values()),r.B.b.joints(),r.B.ac.RAW,path,{})

def run(q):
    a,wh=layout(q)
    t=[(p['id'],p['part'],r.mesh(p)) for p in a];strict=[];fit=[]
    for x,y in list(product(t,r.left_right(q,'v3')))+list(combinations(t,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        (fit if frozenset((x[0],y[0])) in wh or r.intended(x[0],y[0],'v3') else strict).append([x[0],y[0],v])
    return {'q':q,'known_fit':fit,'non_mating':strict}
if __name__=='__main__':
    rows=[]
    for q in (0.,6.,12.):
        x=run(q);rows.append(x)
        print(q,len(x['known_fit']),len(x['non_mating']),x['non_mating'][:8],flush=True)
        export(q,P/f'rocker-closed-reaction-{int(q):02}.mpd')
    (P/'turntable-rocker-closed-reaction-home.json').write_text(json.dumps({'scope':'HOLD no load, no powered actuator, no shaft capture, full dynamics not inferred','rows':rows},indent=2)+'\n')
