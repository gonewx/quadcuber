"""Replay two recorded 428 corner cases through the frozen native exporter only."""
import argparse,json
from pathlib import Path
def main():
    q=argparse.ArgumentParser()
    q.add_argument('--repo',type=Path,required=True);q.add_argument('--model-cache',type=Path,required=True)
    q.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'input')
    a=q.parse_args()
    h=a.repo/'mechanical/experiments/three-way/stock-technic/in-hand'
    p=h/'five-x-heel-export.py'
    src=p.read_text()
    signature="def output(root,d,summary,path):"
    selector="if x['offset_mm']==[.5,.25,-.5]"
    old_header="       '0 One sample only [X +0.50,Y +0.25,Z -0.50] mm; ideal cube not part of the model.',"
    assert src.count(signature)==src.count(selector)==src.count(old_header)==1
    src=src.replace(signature,"def output(root,d,summary,path,offset):").replace(selector,"if x['offset_mm']==offset").replace(
        old_header,"       f'0 Exact numeric replay of frozen audit [X,Y,Z]={offset} mm. Ideal cube omitted, no physical motion granted.',")
    ns={'__file__':str(p),'__name__':'isolated_frozen_exporter'}
    exec(compile(src,str(p),'exec'),ns)
    dataset=json.loads(a.model_cache.read_text())
    verdict=json.loads((h/'five-x-heel-short-stop-audit.json').read_text())
    for code,offset in [('neutral',[0,0,0]),('blocked-down',[0,-.25,0])]:
        ns['output'](a.repo,dataset,verdict,a.output/('heel428-'+code+'.mpd'),offset)
if __name__=='__main__':main()
