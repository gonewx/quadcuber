#!/usr/bin/env python3
"""Build one offline HTML from byte-identical frozen trace logs."""
import argparse,base64,gzip,hashlib,json
from pathlib import Path
SOURCE={
'a':{'file':'legal-a.trace.json.gz','sha256':'59250ceae15cb540eaa0b583de68be01079089b299aa7cb5491ac25c97b58f38','matches':12185,'frames':42365,'stages':373},
'b':{'file':'legal-b.trace.json.gz','sha256':'4e2c2fc3df08b899d95337bf685c380b69a71a8f3f478bf4635264f5cd7ad9af','matches':10987,'frames':43234,'stages':370}}
REV='9b1bc6115f4940d5227bad8dd282f9b5c32c9e27'
def verify_source(folder,m):
    raw=(Path(folder)/m['file']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=m['sha256']:raise ValueError(m['file']+' has wrong published SHA256')
    t=json.loads(gzip.decompress(raw));g=t['geometry'];p=t['physical']
    if (t['mode'],p['release'],p['actuatorOutput'],p['stickersCommitted'])!=('OFFLINE_ONLY_HOLD',False,False,0):
        raise ValueError('Unexpected physical claims in trace')
    if (len(t['algorithm']['moves']),len(t['stages']),g['totalFrames'],g['exactGridMatchFrames'])!=(22,m['stages'],m['frames'],m['matches']) or not t['frameReplay']['verified'] or not t['algorithm']['verifiedWithIndependentFaceletReplay']:
        raise ValueError('Unexpected replay state in trace')
    return raw
def pack(template,folder):
    h=Path(template).read_text()
    x='\n'.join(f'<script type="application/octet-stream" id="case-{k}">{base64.b64encode(verify_source(folder,m)).decode()}</script>' for k,m in SOURCE.items())
    for marker,value in {'@@STOCK_ASSETS@@':x,'@@STOCK_SOURCES@@':json.dumps(SOURCE,separators=(',',':')),'@@STOCK_REVISION@@':REV}.items():
        if h.count(marker)!=1:raise ValueError('Missing or repeated template marker '+marker)
        h=h.replace(marker,value)
    return h
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path)
    p.add_argument('--template',type=Path, default=Path(__file__).with_name('trace-review.template.html'))
    p.add_argument('--output',type=Path,default=Path('600-offline-trace-review.html'))
    a=p.parse_args();a.output.write_text(pack(a.template,a.evidence))
    print(a.output.name,a.output.stat().st_size,hashlib.sha256(a.output.read_bytes()).hexdigest())
