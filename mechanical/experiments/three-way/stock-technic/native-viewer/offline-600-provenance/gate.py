"""Offline admission of pinned review traces to mathematical-only evidence."""
import base64,gzip,hashlib,json,pathlib,re,sys
from baseline import verify,solved
PAGE='4e5298bdb4e0dca1a708cdac5382bbf500cba154fe49efad0c2620e307006e6c'
GATES={
 'a':('59250ceae15cb540eaa0b583de68be01079089b299aa7cb5491ac25c97b58f38',373,42365,12185),
 'b':('4e2c2fc3df08b899d95337bf685c380b69a71a8f3f478bf4635264f5cd7ad9af',370,43234,10987)}
def need(ok,reason):
 if not ok: raise ValueError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()
def admission(k,d):
 _,nstages,nframes,nmatches=GATES[k]
 p=d['physical']; f=d['frameReplay']; geom=d['geometry']; src=d['sources']
 need(d['schema']=='quadcuber-600-trace/v1' and d['mode']=='OFFLINE_ONLY_HOLD','MODE')
 need(p['release'] is False and p['actuatorOutput'] is False and all(type(p[x]) is int and p[x]==0 for x in ('stickersCommitted','observationsIngested')),'PHYSICAL_LOCK')
 need(f['verified'] is True and f['physicalStickerUpdates']==0,'FRAME_REPLAY_LOCK')
 need(len(d['stages'])==f['stagesReplayed']==nstages and (geom['totalFrames'],geom['exactGridMatchFrames'])==(nframes,nmatches),'COUNTS')
 need(src['parts']==600 and src['proofCommit']=='158a4095bfb0b93e731417f627d0c0709c7171ed' and src['proofSHA256']=='f5e0cc24613764f3498e34d02ff384f9a53ec2d209c3b7f425cc56d875b2a8d0','SOURCE_PIN')
 final,n=verify(d)
 need(n==f['mathematicalLayerTransitions']==22 and final==solved,'TERMINAL')
 return dict(id=k,source=src['proofCommit'],inputFacelets=d['input']['facelets'],terminal=final,turns=n,stages=nstages,frames=nframes,gridMatches=nmatches)
def package(page):
 need(sys.flags.optimize==0,'PYTHON_ASSERTIONS_DISABLED')
 need(sha(page)==PAGE,'HTML_SHA256')
 blobs=re.findall(r'<script[^>]*id="case-([ab])"[^>]*>(.*?)</script>',page.decode(),re.S)
 need([k for k,_ in blobs]==['a','b'],'CASE_SET')
 cases=[]
 for k,data in blobs:
  raw=base64.b64decode(''.join(data.split()),validate=True)
  digest=sha(raw)
  need(digest==GATES[k][0],'TRACE_SHA256')
  cases.append(dict(admission(k,json.loads(gzip.decompress(raw))),traceSHA256=digest))
 need(len(set(c['inputFacelets'] for c in cases))==2,'DISTINCT_INPUTS')
 return dict(schema='quadcuber-local-evidence/v1',claim='PINNED_FIXTURES_MATHEMATICAL_ONLY',fixtureProvenance='bundled legal-a/legal-b only',userScramblesConfirmed=False,browserVerified=False,mechanicsVerified=False,physicalSolveVerified=False,geometryProofRecomputed=False,faceOrder='URFDLB',htmlSHA256=PAGE,cases=cases)
if __name__=='__main__':
 try: print(json.dumps(package(pathlib.Path(sys.argv[1]).read_bytes()),sort_keys=True,indent=2))
 except (ValueError,AssertionError,KeyError,TypeError,IndexError,OSError) as e: sys.exit('REFUSED: '+(str(e) or 'SEMANTIC_TURN'))
