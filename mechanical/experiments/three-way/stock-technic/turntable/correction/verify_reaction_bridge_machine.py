#!/usr/bin/env python3
"""Separate 473-part original-cup / fixed-cage test. Does not affect 448 snapshots."""
import sys
from pathlib import Path
import audit_integrated_dynamics as dyn
import verify_opposed_machine_envelope as cup
import build_integrated_turntable_candidate as whole
import build_wide_rack_full_fit as fit
from screen_wide_reaction_bridge import candidate

def main():
    S,keys,_=candidate()
    A,*B=fit.cup_lay()
    for k in keys:A[k]=S[k]
    H=Path(__file__).resolve().parent/'wide-full-fit'/'reaction-machine'
    H.mkdir(parents=True,exist_ok=True)
    whole.b.here=H
    whole.lay=lambda:(S,[],{})
    dyn.main()
    whole.dual.build=lambda:(A,*B)
    sys.argv=['cup','--coupled']
    cup.main()
if __name__=='__main__':main()
