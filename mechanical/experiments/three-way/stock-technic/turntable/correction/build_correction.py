#!/usr/bin/env python3
"""Native local base correction, from read-only dd9887f. Does not overwrite the frozen files."""
from collections import Counter
from pathlib import Path
import csv,json,os,subprocess,sys
here=Path(__file__).resolve().parent
root=Path(os.environ.get('QC_FROZEN','/tmp/qc-stock-base')).resolve()
td=root/'mechanical/experiments/three-way/turntable'
sys.path.insert(0,str(td))
import audit_contact_pairs as ac
import build_complete as b
import design as d
from native_check import bounds,crossing,gap

SOURCE='dd9887f89cb694b91a218a5c93368be3f4a5aa34'
zbeam=d.I; xbeam=d.rot('y',90); pin_y=d.rot('z',90)

def layout():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==SOURCE
    originals={n['id']:dict(n) for n in ac.c.N}
    parts={k:dict(v) for k,v in originals.items()}
    parts['motor-table']['position']=[40,-80,0]
    parts['motor-table']['note']='Lowered along unchanged output axis; mounting lugs + original-stock pin reacted through 2 arms.'
    axle=parts['motor-drive-axle']
    axle.update(position=[40,-64,0],partId='3706',meshId='3706.dat',note='6L; 20T/60T centers remain 40 mm. Shaft support, gear torque and lash require physical test.')
    removed=[]
    blank=lambda k: (removed.append(k),parts.pop(k))[-1]
    def add(k,p,xyz,q=d.I,color=72):
        assert k not in parts and str(p)+'.dat' in ac.RAW
        n={'id':k,'parent':'frame','position':list(xyz),'quaternion':q,'partId':str(p),
            'meshId':str(p)+'.dat','color':color,'includeInBom':True}
        parts[k]=n
        return k
    patch_lug=[]
    for z in (16,32):
        k=add(f'fix-arm-{z}',32316,(0,-72,z),xbeam)
        p=add(f'fix-motor-pin-{z}',2780,(16,-76,z),pin_y,0)
        t=add(f'fix-arm-spine-pin-{z}',2780,(-16,-68,z),pin_y,0)
        patch_lug.append({'lug_center_mm':[16,-80,z],'rigid_spacing_mm':16,'axis':'Y',
                          'stock_rows':[p,k,t],'bridge_to_original':'fix-motor-spine → left factory-founded foundation at two 48 mm-separated rows'})
    add('fix-motor-spine',32525,(-16,-64,24),zbeam)
    for z in (0,48):
        # At the motor window the full set of old right beam rows is transferred down.
        # Left top rows would cross the new spine; return through a proper stacked spacer instead.
        for y in (-80,-64):blank(f'cross-bed-1-{y}-{z}')
        blank(f'cross-bed--1--64-{z}')
        for x in (-72,-8,8,72):blank(f'cross-pin-{x}-{z}')
        add(f'fix-spine-spacer-{z}',43857,(-16,-72,z+4 if z==0 else z-4),zbeam)
        add(f'fix-spine-return-pin-{z}',6558,(-16,-72,z),pin_y,1)
        add(f'fix-left-existing-stack-pin-{z}',6558,(-72,-80,z),pin_y,1)
        # Place transverse members in two separate layers; overlap is at pin bores, never at one co-located beam end.
        add(f'fix-underpan-right-{z}',32278,(24,-112,z),xbeam)
        add(f'fix-underpan-left-{z}',40490,(-48,-104,z),xbeam)
        for x in (-32,-24):add(f'fix-underpan-lap-{x}-{z}',2780,(x,-108,z),pin_y,0)
        # Tall external return posts: each stack has independent longitudinal hole columns.
        for x in (-72,72):
            add(f'fix-low-spacer1-{x}-{z}',32523,(x,-96,z),zbeam)
            h=z-8 if z==0 else z+8
            add(f'fix-upper-column-pin-{x}-{z}',2780,(x,-92,h),pin_y,0)
            if x>0:
                add(f'fix-low-spacer2-{x}-{z}',32523,(x,-104,z),zbeam)
                add(f'fix-deep-column-pin-{x}-{z}',6558,(x,-104,z),pin_y,1)
            else:
                add(f'fix-deep-column-pin-{x}-{z}',2780,(x,-100,z),pin_y,0)
    for z in (0,48):
        add(f'fix-front-sole-right-{z}',32523,(80,-120,z),zbeam,0)
        add(f'fix-front-sole-right-pin-{z}',2780,(80,-116,z),pin_y,0)
        add(f'fix-front-sole-left-shim-{z}',32523,(-80,-112,z),zbeam,0)
        add(f'fix-front-sole-left-{z}',32523,(-80,-120,z),zbeam,0)
        add(f'fix-front-sole-left-pin-{z}',6558,(-80,-112,z),pin_y,1)
    for x in (-72,72):
        blank(f'foot-{x}-32')
        # Do not stand the machine on the relocated lower crossbeams. Give the old rear feet equal datum.
        for y in (-104,-112,-120):add(f'fix-rear-foot-{x}-{y}',32316,(x,y,-112),zbeam,0)
        for z in (-128,-96):add(f'fix-rear-hanging-pin-{x}-{z}',2780,(x,-100,z),pin_y,0)
        for z in (-120,-104):add(f'fix-rear-stack-pin-{x}-{z}',6558,(x,-112,z),pin_y,1)
    meta={'source_sha':SOURCE,'status':'partial native digital correction; manufacture, loaded and manual release not proven',
          'physicalAcceptance':False,'axes':'RH_Y_UP all lengths mm','removed_instances_replaced_by_cradle':removed,
          'motor_load_paths':patch_lug,
          'not_claimed':['other EV3 rocker and its drive coupling','original deck and old moving jaw clearance','foot loaded coplanarity, power or physical grip']}
    return originals,parts,meta

def mv(n,nodes,pose={},k=None):
    ac.N=nodes
    return ac.mesh(n,ac.tris(k or n['meshId'])@ac.c.a.CV,{},pose)

def audit(old,nodes):
    A=mv(nodes['motor-table'],nodes,k='99550c01.dat')
    origA=mv(old['motor-table'],old,k='99550c01.dat')
    case={'native_id':'99550c01.dat','case_bounds_mm':[v.round(5).tolist() for v in bounds(A)],
          'motor_witness_fixed':{},'restored_or_bypassed':{},'expected_mount_pin_surfaces':{},
          'positive_AABB_gaps_mm':{},'zero_or_negative_aabb_without_strict_crossing':{}}
    for k,n in nodes.items():
        if 'meshId' not in n or n['parent']!='frame' or k in ('motor-table','motor-drive-axle'):continue
        B=mv(n,nodes)
        gl=gap(A,B)
        if gl>1e-6:
            case['positive_AABB_gaps_mm'][k]=round(gl,5);continue
        w=crossing(B,A)
        if w is None:
            case['zero_or_negative_aabb_without_strict_crossing'][k]=round(gl,5)
        elif k.startswith('fix-motor-pin-'):
            # Deliberate press fit requires the witness to stay inside the local mounting bore.
            x,y,z=n['position']
            if (w[0]-x)**2+(w[2]-z)**2<3.35**2 and -84.001<=w[1]<=-75.999:
                case['expected_mount_pin_surfaces'][k]=w
            else:case['motor_witness_fixed'][k]=w
        else:case['motor_witness_fixed'][k]=w
    for k in ('ring-bearer--8--56','ring-bearer-8--56','cross-bed-1--64-0','cross-bed-1--80-48','cross-bed-1--64-48','cross-pin-8-48'):
        w=crossing(mv(old[k],old),origA)
        assert w is not None,k
        case['restored_or_bypassed'][k]={'frozen_witness_mm':w,'replacement_present':k in nodes}
        if k in nodes:case['restored_or_bypassed'][k]['case_aabb_gap_mm']=case['positive_AABB_gaps_mm'].get(k)
    # Report new structural non-pin intersections separately without grandfathering the edited positions.
    fixed={k:mv(n,nodes) for k,n in nodes.items() if n.get('meshId') and n['parent']=='frame' and n['partId'] not in ('2780','6558','95658')}
    edited=[k for k in fixed if k.startswith('fix-')]
    nocontract=set(); bad={}
    for k in edited:
        for j,J in fixed.items():
            if j==k or tuple(sorted((j,k))) in nocontract:continue
            nocontract.add(tuple(sorted((j,k))))
            K=fixed[k]
            if gap(J,K)>-1e-6:continue
            w=crossing(J,K)
            if w is not None:bad[k+' + '+j]=w
    case['new_structural_hard_crossings']=bad
    return case

def main():
    old,nodes,meta=layout()
    result=audit(old,nodes)
    payload={**meta,'parts':list(nodes.values()),'case_audit':result}
    path=here/'correction.json'
    path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    (here/'motor-static-proof.json').write_text(json.dumps({**meta,'case_audit':result},ensure_ascii=False,indent=2)+'\n')
    mesh_nodes=[n for n in nodes.values() if n['id'] in ('frame','fixed-ring','motor-table','motor-drive-axle','input_drive','pinion-20')
      or n['id'].startswith(('fix-','foundat','cross-bed','cross-pin','ring-bearer','ring-pin','foot-')) and n['parent']=='frame']
    b.write_mpd(mesh_nodes,b.joints(),b.native(),here/'motor-cradle-study.mpd',{})
    tally=Counter((n['partId'],n['color'],'new' if n['id'].startswith('fix-') else 'modified' if n['id'] in ('motor-table','motor-drive-axle') else 'existing') for n in mesh_nodes if n.get('partId'))
    with (here/'motor-cradle-bom.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['part_id','LDraw_color','scope','instances'])
        for k,v in sorted(tally.items()):w.writerow([*k,v])
    print(json.dumps({k:v for k,v in result.items() if k!='positive_AABB_gaps_mm'},indent=2))
    print('cradle MPD instances',sum(tally.values()))
if __name__=='__main__':main()
