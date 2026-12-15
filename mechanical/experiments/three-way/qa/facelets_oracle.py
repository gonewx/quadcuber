"""Independent 3x3 turn oracle; no QuadCuber or cubejs imports."""
import re
from random import Random

FACES = "URFDLB"
SOLVED = "".join(face * 9 for face in FACES)
VIEW = {
    # The face's outside normal, screen-right axis and screen-up axis.
    "U": ((0,1,0), (1,0,0), (0,0,-1)),
    "R": ((1,0,0), (0,0,-1), (0,1,0)),
    "F": ((0,0,1), (1,0,0), (0,1,0)),
    "D": ((0,-1,0), (1,0,0), (0,0,1)),
    "L": ((-1,0,0), (0,0,1), (0,1,0)),
    "B": ((0,0,-1), (-1,0,0), (0,1,0)),
}
DOT = lambda a,b: sum(x*y for x,y in zip(a,b))
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def clockwise(v,n):
    c = cross(n,v)
    return tuple(DOT(v,n)*n[i]-c[i] for i in range(3))
KEYS = tuple((tuple(n[i]+(col-1)*r[i]+(1-row)*u[i] for i in range(3)),n)
             for n,r,u in VIEW.values() for row in range(3) for col in range(3))
INDICES = {k:i for i,k in enumerate(KEYS)}
def permutation(face):
    n = VIEW[face][0]
    return tuple(INDICES[(clockwise(p,n),clockwise(d,n))] if DOT(p,n)==1 else i
                 for i,(p,d) in enumerate(KEYS))
PERMS = {face:permutation(face) for face in FACES}
def apply(state,moves):
    assert len(state)==54
    state=list(state)
    for m in moves.split() if isinstance(moves,str) else moves:
        assert re.fullmatch(r"[URFDLB][2']?",m),m
        for _ in range({"":1,"2":2,"'":3}[m[1:]]):
            next_state=state.copy()
            for i,j in enumerate(PERMS[m[0]]): next_state[j]=state[i]
            state=next_state
    return "".join(state)
def scramble(seed,count=25):
    rng=Random(seed); out=[]
    for _ in range(count):
        eligible=[f for f in FACES if not out or f!=out[-1][0]]
        out.append(rng.choice(eligible)+rng.choice(("", "2", "'")))
    return out
def illegal():
    def swap(state,i,j):
        arr=list(state); arr[i],arr[j]=arr[j],arr[i]; return "".join(arr)
    # Flip UF; change face-center identity; and break facelet counts.
    return [swap(SOLVED,7,19), swap(SOLVED,4,13), SOLVED[:-1]+"U", "URFDLB"]
if __name__=="__main__":
    assert len(INDICES)==54
    # Asymmetric sticker identities discriminate direction; URF top sticker
    # travels on U clockwise to the UFL top position.
    ids="".join(chr(65+i) for i in range(54))
    assert apply(ids,"U")[6]==ids[8]
    assert apply(ids,"F")[9]==ids[6]
    for f in FACES:
        assert apply(ids,[f,f+"'"])==ids
        assert apply(ids,[f+"2",f+"2"])==ids
    for s in range(32):
        moves=scramble(s); inv=[m.rstrip("'") if m.endswith("'") else m if m.endswith("2") else m+"'" for m in moves[::-1]]
        assert apply(apply(SOLVED,moves),inv)==SOLVED
    print("independent 54-index oracle: six face laws; 32 fixed seeds")
