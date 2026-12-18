#!/usr/bin/env python3
"""Return load from the stock auxiliary-pin head into the original static side frame."""
from pathlib import Path
import hashlib
source=Path(__file__).resolve().parent.parent / "independent-61-right-stock-return" / "audit.py"
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=="c69397e1fe7eb113aeddc23da8af47770518b27b2bfd9edc37699f4a0ba61cf6"
definitions, separator, _=data.decode().partition("\noldnew={}\n")
assert separator
exec(compile(definitions,str(source),"exec"))
S=right(14); W={**A,**{k:mesh(n) for k,n in S.items()}}
add={}
def a(k,p,c,q):
    add[k]=node(k,p,c,q);W[k]=mesh(add[k])
a("brace",32140,[32,-96,40],r("x",90))
a("brace-root",6558,[32,-80,32],r("y",-90))
a("aux-pin",32054,[40,-72,32],r("y",-90))
a("retainer-root",15100,[48,-72,8],[.5,-.5,-.5,.5])
a("retainer-stop",43857,[44,-72,16],[.5,.5,.5,.5])
a("retainer-side-pin",2780,[48,-72,12],r("y",-90))
def cut(g,v,sign,bound,tol=1e-7):
    return g[(sign*(g[:,:,v]-bound)>=-tol).all(1)]
head=cut(W["aux-pin"],2,-1,28)
def allpath(key,g,delta,skip):
    return {k:w for k,h in W.items() if k!=key and k not in skip and (w:=pressure(g,h,delta)) is not None}
result={
 "Scope": "Local right side, only nominal geometry; no real release or motion.",
 "placed":add,
 "head_pressure_forward":pressure(head,W["Zrail/1"],Z),
 "head_pressure_back":pressure(head,W["retainer-stop"],-Z),
 "stop_reacts_on_root":pressure(W["retainer-stop"],W["retainer-root"],-Z),
 "service":{},
}
result["service"]["remove_support_pin_+Z40"]=allpath("retainer-side-pin",W["retainer-side-pin"],40*Z,set())
result["service"]["remove_stop_+X24_when_dedicated_pin_removed"]=allpath("retainer-stop",W["retainer-stop"],24*X,{"retainer-side-pin"})
result["service"]["remove_aux_-Z40_when_stop_and_dedicated_pin_removed"]=allpath("aux-pin",W["aux-pin"],-40*Z,{"retainer-stop","retainer-side-pin"})
result["n1_no_side_pin_stop_PLUS_X_8"]=allpath("retainer-stop",W["retainer-stop"],8*X,{"retainer-side-pin"})
O=np.array([40,-104,32])
g=["retainer-root","retainer-stop","retainer-side-pin"]
result["independent_root_loss_plus_Y24_with_gate_pin_intact"]={
    f"{k} vs {j}":w for k in g for j,h in W.items() if j not in g and (w:=pressure(W[k],h,24*Y)) is not None
}
result["without_new_stop_aux_pin_fault"]={}
for d in (0,4.,7.2,7.9,8,12):
    pin=W["aux-pin"]-d*Z
    result["without_new_stop_aux_pin_fault"][d]={
        "distal_cylindrical_zone_overlap_bound":max(0,min(43.2,44-d)-36.8),
        "all_case_minus":strict(pitch(pin,-1,O),W["brace"]),
        "all_case_plus":strict(pitch(pin,1,O),W["brace"]),
    }
print(json.dumps(result,indent=2))
