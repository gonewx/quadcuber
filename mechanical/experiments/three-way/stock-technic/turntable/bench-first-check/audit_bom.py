#!/usr/bin/env python3
"""Independent read-only audit of the 2ab1e370 frozen 600 stock trial."""
import argparse,csv,hashlib,io,json,re,subprocess
from collections import Counter
from pathlib import Path
REV='2ab1e370aaf993b19829c6c44450ec9c0934828c'
SUB='mechanical/experiments/three-way/stock-technic/turntable/'
C=SUB+'correction/'
D=C+'geekservo-fit/combined-preload/drive-end-n2/'
F=D+'572-four-point-preload-trial.mpd'
FULL=D+'600-full-native-instance-bom.csv'
EMPTY=D+'600-measured-signed-bench.csv'
DELTA=D+'600-confirmed-stock-model-deltas.csv'
FORBID={'32017','3032','3710'}
THIN={'32449','41677'}
ACTUAL={'physical_channel_id','actual_preload_N','actual_inward_mm','position_U_mm','force_U_N','actual_restored_travel_mm','hard_stop_and_unpowered_retained'}
def get(repo,filename):
    return subprocess.check_output(['git','-C',str(repo),'show',f'{REV}:{filename}'])
def norm(s):return s.strip().replace('\\','/').lower()
def parts(raw):
    blocks={};start=None;current=None
    for line in raw.decode('utf-8-sig').splitlines():
        if re.match(r'^0\s+FILE\s',line,re.I):
            name=norm(line.split(maxsplit=2)[2])
            if name in blocks:raise ValueError('duplicate '+name)
            if start is None:start=name
            blocks[name]=[];current=name
        elif re.match(r'^0\s+NOFILE\s*$',line,re.I):
            current=None
        elif current is not None:
            blocks[current].append(line)
    return start,blocks
def read_refs(lines):
    return [norm(x.strip().split(maxsplit=14)[14]) for x in lines if x.lstrip().startswith('1 ')]
def review(repo):
    raw=get(repo,F);root,blocks=parts(raw)
    assert root=='turntable-complete.ldr'
    placement=Counter(read_refs(blocks[root]))
    assert all(x.endswith('.dat') and '/' not in x for x in placement)
    expected={r['part_id']+'.dat':int(r['qty']) for r in csv.DictReader(io.StringIO(get(repo,FULL).decode()))}
    assert dict(placement)==expected and sum(placement.values())==600
    visited=set();parent={}
    def recurse(x):
        if x in visited:return
        visited.add(x)
        assert x in blocks,x
        for a in read_refs(blocks[x]):
            parent.setdefault(a,x);recurse(a)
    recurse(root)
    valid=[]
    for dat,n in sorted(placement.items()):
        p=dat.removesuffix('.dat'); lines=blocks[dat]
        title=next(x.removeprefix('0 ').strip() for x in lines if x.strip())
        name=next((x.split(maxsplit=2)[2] for x in lines if x.startswith('0 Name: ')),None)
        native=next((x for x in lines if '!LDRAW_ORG' in x),'')
        license=next((x for x in lines if '!LICENSE' in x),'')
        assert norm(name or '')==dat and native and license,(dat,n,title,native,license)
        subcodes=read_refs(lines)
        can_be_thin=bool(re.search(r'Beam.+(?:x\s*0\.5|Thin)',title,re.I))
        axles=[tuple(float(q) for q in l.split()[2:5]) for l in lines
               if l.lstrip().startswith('1 ') and 'axlehol4.dat' in l]
        if can_be_thin:
            assert p in THIN,p
            assert {q[2] for q in axles}=={'32449':{-30.,30.},'41677':{0.,20.}}[p]

        valid.append(dict(id=p,qty=n,title=title,native_status=native.removeprefix('0 '),
            license=license.removeprefix('0 '),needs_thin_hole_physical_check=can_be_thin,
            axlehole_primitive_references=sum('axlehol' in a for a in subcodes),
            distinct_end_axlehole_centres_LDU=';'.join(','.join(f'{v:g}' for v in q) for q in sorted(set(axles))) if can_be_thin else '',
            peer_suffix='Catalog reference, NOT stock confirmation'))
    matches={p:sorted(k for k in visited if k.removesuffix('.dat').split('/')[-1]==p or
                               any(re.search(r'\b'+p+r'\b',s,re.I) for s in blocks[k] if 'alias' in s.lower())) for p in FORBID}
    assert not any(matches.values()),matches
    roots=[r for r in valid if r['needs_thin_hole_physical_check']]
    assert {r['id'] for r in roots}==THIN and all(r['axlehole_primitive_references']>=2 for r in roots),roots
    empty=list(csv.DictReader(io.StringIO(get(repo,EMPTY).decode())))
    right={'lower_free':'−Y','lower_driven':'−Y','upper_free':'+Y','upper_driven':'+Y'}
    repeated=Counter((r['external_stock_entity'],r['reading_phase']) for r in empty)
    assert len(empty)==32 and len(repeated)==32 and all(v==1 for v in repeated.values())
    assert set(r['external_stock_entity'] for r in empty)==set(right) and all(
        r['status']=='not_measured' and r['actual_direction']==right[r['external_stock_entity']] and
        not any(r[k] for k in ACTUAL) for r in empty)
    assert all(sum(v==k for v,p in repeated)==8 for k in right)
    decisions=[r for r in csv.DictReader(io.StringIO(get(repo,DELTA).decode()))]
    assert sum(int(r['600_minus_572']) for r in decisions)==28
    assert all(expected[r['stock_part_id']+'.dat']==int(r['600_all_four_neutral']) for r in decisions)
    package={x:hashlib.sha256(get(repo,x)).hexdigest() for x in (F,FULL,EMPTY,DELTA,
        C+'600-oem-unpowered-fit-and-first-measurement.md',C+'four_point_preload_measured_gate.py',C+'geekservo_zlock_measure_gate.py')}
    return dict(frozen_commit=REV,model_instance=sum(placement.values()),stock_ID_count=len(placement),reachable_native_files=len(visited),
        forbidden_in_reachable_or_alias_matches=matches,models=valid,blanks_rows=len(empty),actual_fields_all_empty=True,
        not_measured=int(sum(r['status']=='not_measured' for r in empty)),
        ev3_large_motor_95658_included_qty=expected["95658.dat"],geekservo_exact_physical_case_and_shaft_not_in_600_MPD=True,physical_release=False,sha256=package)
def main():
    a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,default=Path('/tmp/qc-stock-base'));a.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    q=a.parse_args();v=review(q.repo)
    (q.out/'600-independent-bom-audit.json').write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
    with (q.out/'600-native-ordering-audit.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=v['models'][0].keys(),lineterminator='\n');wr.writeheader();wr.writerows(v['models'])
    print(v['model_instance'],v['stock_ID_count'],v['reachable_native_files'],v['blanks_rows'],v['forbidden_in_reachable_or_alias_matches'])
if __name__=='__main__':main()
