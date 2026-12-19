import pathlib,sys,re,base64,gzip,json,hashlib
F="URFDLB"
solved="".join(f*9 for f in F)
axes=[
((0,1,0),(1,0,0),(0,0,1)),
((1,0,0),(0,0,-1),(0,-1,0)),
((0,0,1),(1,0,0),(0,-1,0)),
((0,-1,0),(1,0,0),(0,0,-1)),
((-1,0,0),(0,0,1),(0,-1,0)),
((0,0,-1),(-1,0,0),(0,-1,0))]
keys=[(tuple(n[i]+(c-1)*r[i]+(h-1)*d[i] for i in range(3)),n) for n,r,d in axes for h in range(3) for c in range(3)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cw(v,n):
 x,y,z=n;a,b,c=v
 return tuple(dot(v,n)*v0+v1 for v0,v1 in zip(n,(b*z-c*y,c*x-a*z,a*y-b*x)))
def apply(s,m):
 assert re.fullmatch("[URFDLB]['2]?",m)
 n=axes[F.index(m[0])][0]
 for _ in range(3 if m.endswith("'") else 2 if m.endswith("2") else 1):
  t=list(s)
  for i,(p,f) in enumerate(keys):
   if dot(p,n)==1:t[keys.index((cw(p,n),cw(f,n)))]=s[i]
  s="".join(t)
 return s
def verify(d):
 s=d['input']['facelets'];ms=d['algorithm']['moves'];tr=[x for x in d['stages'] if x.get('predictionOnly')]
 assert sorted(s)==sorted(solved) and s!=solved and len(tr)==len(ms)
 for i,(m,h) in enumerate(zip(ms,tr)):
  q=h['predictionOnly'];assert h['name']=='bottom_layer_turn' and h['seq']==i and q['move']==m and q['before']==s
  s=apply(s,m);assert q['after']==s
 assert s==solved==d['algorithm']['lastPredictedFacelets']
 return s,len(tr)
def main(path):
 b=pathlib.Path(path).read_bytes()
 assert hashlib.sha256(b).hexdigest()=="4e5298bdb4e0dca1a708cdac5382bbf500cba154fe49efad0c2620e307006e6c"
 found=re.findall(r'<script[^>]*id="case-([ab])"[^>]*>(.*?)</script>',b.decode(),re.S)
 assert [k for k,_ in found]==list("ab")
 for k,p in found:
  raw=base64.b64decode(p);d=json.loads(gzip.decompress(raw))
  s,count=verify(d)
  print(k,hashlib.sha256(raw).hexdigest(),count,len(d['stages']),s)
if __name__=="__main__":main(sys.argv[1])
