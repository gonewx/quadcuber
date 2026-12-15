"""Combine grounded rear triangulated stock chassis and 5713 double-stop at a short bearing."""
import argparse,importlib.util,json,math
from itertools import combinations,product
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('base',P/'turntable-rocker-closed-reaction.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
r=base.r;X,Y,Z=r.X,r.Y,r.Z
def layout(q,v=0):
    old,fit=base.layout(q)
    names={'closure-front-reaction-rail','closure-journal','closure-8L-drive-axle'}
    pref=('closure-top','closure-drop','closure-tie')
    a=[v for v in old if v['id'] not in names and not v['id'].startswith(pref)]
    y0=16.+math.sqrt(455.)
    def put(id,n,xyz,R,col=72):
        a.append(dict(id=id,part=str(n)+'.dat',xyz_mm=np.array(xyz),rot=np.array(R),color=col))
    def match(i,j):fit.add(frozenset((i,j)))
    back=np.column_stack((-Z,-X,Y));pinz=np.column_stack((Z,Y,-X));rail=np.column_stack((Y,Z,X))
    put('low-grounded-cross-rail',32316 if v==0 else 32524,(0,y0+24,-60),rail)
    support=16. if v==0 else 24.
    for tag,sg in (('L',-1),('R',1)):
        w='low-grounded-sided-link-'+tag
        i='low-grounded-crosspin-'+tag
        put(i,2780,(8*sg,y0+24,-64),pinz,0)
        match(i,'closure-wall-'+tag);match(i,'low-grounded-cross-rail')
        f='low-grounded-side-port-'+tag
        z_side=-68. if v==2 else -52.
        front=np.column_stack((Z,X,Y))
        put(f,15100,(support*sg,y0+24,z_side),back if v!=2 else front,0);match(f,'low-grounded-cross-rail')
        c='low-grounded-side-pin-'+tag
        put(c,2780,(support*sg,y0+28,z_side),r.PIN_Y,0)
        match(c,w);match(c,f)
        put(w,32316 if v==2 else 32523,(support*sg,y0+32,-52 if v==2 else -44),r.axes(Z))
        j='low-grounded-journal-pin-'+tag
        put(j,2780 if v==0 else 6558,(support*sg,y0+36+(2. if v else 0.),-44),r.PIN_Y,0)
        if v:
            shim='low-grounded-stock-thin-spacer-'+tag
            put(shim,41677,(support*sg,y0+38,-44),r.axes(Z),71)
            match(j,shim)
        match(j,w);match(j,'mounted-7L-real-bearing-beam')
    # Stock keyed stem, head & upper enclosure: lower original unsupported return components excluded.
    keep={'mounted-full-crank-axle','mounted-7L-real-bearing-beam'}
    for v in r.model(q,'mount-crosshead'):
        k=v['id']
        if k not in keep and not k.startswith('crosshead-'):continue
        row=v.copy();row['xyz_mm']=row['xyz_mm']+np.array([0.,y0+40-80+(4. if v else 0.),0.])
        a.append(row)
    return a,fit

def export(q,v,path):
    src=r.assembly()
    ns={k:src[k] for k in ('frame','center-y','center-z','coupler','guide-fixed-long-43','left:guide-fixed-long-43')}
    for k,d in (('rack-yoke--44',1),('left:rack-yoke--44',-1)):
        n=src[k].copy();n['parent']='coupler';n['position']=[n['position'][0]+q*d,*n['position'][1:]];ns[k]=n
    for a in layout(q,v)[0]:
        k=a['id'];ns[k]=dict(id=k,partId=a['part'].removesuffix('.dat'),meshId=a['part'],position=a['xyz_mm'].tolist(),
                  quaternion=Rotation.from_matrix(a['rot']@r.CV).as_quat().tolist(),parent='coupler',color=a['color'],includeInBom=True)
    r.B.b.write_mpd(list(ns.values()),r.B.b.joints(),r.B.ac.RAW,path,{})

def audit(q,v=0,axial_slide=0.):
    a,wh=layout(q,v)
    for n in a:
        if n['id'] in ('mounted-full-crank-axle','crosshead-captured-pin'):
            n['xyz_mm']=n['xyz_mm']+np.array([0.,float(axial_slide),0.])
    t=[(p['id'],p['part'],r.mesh(p)) for p in a];strict=[];fit=[]
    legacy=r.left_right(q,'v3')
    if v==2:
        legacy=[p for p in legacy if not p[0].startswith('fixed-3191-L-')]
    for x,y in list(product(t,legacy))+list(combinations(t,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        (fit if frozenset((x[0],y[0])) in wh or r.intended(x[0],y[0],'mount-crosshead') else strict).append([x[0],y[0],v])
    return {'q':q,'known_fit':fit,'non_mating':strict}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--version',type=int,choices=(0,1,2),default=2);a.add_argument('--exports',action='store_true');a.add_argument('--slide',type=float,default=0.);cfg=a.parse_args();v=cfg.version
    rows=[]
    for q in (0.,0.5,1.,6.,12.):
        x=audit(q,v,cfg.slide);rows.append(x)
        print(q,len(x['known_fit']),len(x['non_mating']),x['non_mating'][:12],flush=True)
        if cfg.exports and q in (0.,6.,12.):export(q,v,P/f'rocker-integrated-short-v{v}-{int(q):02}.mpd')
    tag='home' if not cfg.slide else f'signed-slide-{cfg.slide:g}-mm'
    (P/f'turntable-rocker-shorted-captured-v{v}-{tag}.json').write_text(json.dumps({'shaft_axial_slide_mm':cfg.slide,'shaft_roll':'keyed with rocker phase','scope':'HOLD screen exact stock closed reaction frame and short bearing with original 5713 stock cage; no power, no dynamics or loading inferred.', 'rows':rows},indent=2)+'\n')
