"""No CAD viewer dependency; verify the pose-only delivery and refusals."""
import hashlib,json,math,re,sys
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
def main():
    d=Path(sys.argv[1]);mp=(d/"external50-native-exit-4-reference.mpd").read_bytes()
    j=json.loads((d/"external50-native-exit-4.json").read_text())
    assert sha(mp)==j["placementReferenceMPDSHA256"]
    assert j["noEmbeddedMeshes"] and j["noCommandOrHardwareAPI"]
    assert not j["physicalAcceptance"] and not j["realBrowserVerified"]
    rows=[]
    scopes=re.split(rb'(?m)^0 FILE ',mp)[1:]
    assert len(scopes)==4 and set(j["orderedInspectionKeys"])==set(j["stages"])
    assert all(re.match(rb'^(?:[01]) ',line) for line in mp.splitlines())
    assert all(not re.search(rb"(?:88738|geekservo)[.]dat",p,re.I) for p in scopes)
    ids=sorted(j["requiredSeparateOfficialLibrary"])
    assert ids==["11478.dat","2780.dat","32523.dat","32524.dat","3708.dat","64179.dat"]
    for k,s in zip(j["orderedInspectionKeys"],scopes,strict=True):
        e=j["stages"][k]
        assert not e["physicalAuthorization"] and e["digitalSuccessor"] is None
        assert e["originalNativeRoot"]==s.splitlines()[0].decode()
        assert sha(b"0 FILE "+s)==e["originalLibraryReferenceBlockSHA256"]
        rr=[str(x.decode()).split() for x in s.splitlines() if x.startswith(b"1 ")]
        assert len(rr)==50 and sorted({q[14] for q in rr})==ids
        assert not any(len(q)!=15 for q in rr)
        rows.append(rr)
    assert [len(j["stages"][k]["geometryEvidence"]["strictNonmates"]) for k in j["orderedInspectionKeys"]]==[0,0,0,4]
    assert [j["stages"][k]["geometryEvidence"]["ideal56TopYHeightGap_mm"] for k in j["orderedInspectionKeys"]]==[-32,0,2,8.25]
    for target,k in zip(rows,j["orderedInspectionKeys"],strict=True):
        elev=j["stages"][k]["leftYOffset_mm"]
        assert elev==j["stages"][k]["rightYOffset_mm"]
        for i,(a,b) in enumerate(zip(rows[0],target,strict=True)):
            assert a[:3]==b[:3] and a[4:]==b[4:]
            assert math.isclose(float(b[3])-float(a[3]),0 if i<34 else -elev/.4,abs_tol=1e-10)
    assert j["lastItemIsSeparateRejectionOnly"]
    assert j["same50IndependentNoShoulderNegative"]["samplesPerDirection"]==225
    print("Verified 4 roots × 50 type-1 native references, 34 unchanged and 16 Y-only; no meshes, no actuator or auto-successor.")
if __name__=="__main__":main()
