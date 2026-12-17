import copy, json, os, sys, pathlib, subprocess, tempfile, unittest
import contract as qc
HERE=pathlib.Path(__file__).resolve().parent
PROOF=HERE.parents[1]/'turntable/direct-95658-fourface/empty33-five-stations/actual-five-source.json'
LEGACY_TEMPLATE=HERE.parent/'local-action-source/source/table/table-markup.template'
LEGACY_SHA='48c8a6c11a175c10adafe9b31011eb8d045d486e92ab26d3cd31b2e3f6130fd6'
OLD_HTML_SHA='542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c'
I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]

class SingleAxis(unittest.TestCase):
    def setUp(self):
        self.ref=qc.exact_proof(PROOF); self.pos=self.ref['levels'];self.case=self.ref['fixedCase']
        self.start=dict(schema='quadcuber.33.empty.render-witness/v1',scope='unpowered-empty-local-coupon',
                        trialKey=qc.TRIAL,routeSHA256=self.ref['route'],poseSHA256=self.pos[0]['posePlacementSHA256'],
                        stationIndex=0,frameSerial=17,requestSerial=0,commitSerial=5,lastOutcome='none',
                        lastReason=None,
                        fixtureRootWorld=I,cameraWorld=I,cameraProjection=[2]+I[1:],
                        rotorWorld=self.case,statorWorld=self.case,rotorId='99617c01-rotor',statorId='99550c01-case',
                        fixedRowsSHA256=self.ref['fixedRows'],viewport=[1000,700,1],drawnTriangles=800)

    def end(self, s):
        return dict(s,stationIndex=1,poseSHA256=self.pos[1]['posePlacementSHA256'],frameSerial=s['frameSerial']+1,
                    requestSerial=s['requestSerial']+1,commitSerial=s['commitSerial']+1,lastOutcome='accepted',lastReason=None,
                    rotorWorld=qc.mul(self.case,self.pos[1]['jointMatrixInFixedOemCaseRowMajor']))

    def unsupported(self, asset, exact):
        p=subprocess.run([sys.executable,'-B',str(HERE/'contract.py'),'--proof',str(PROOF),'--html',str(asset),
                         '--approved-html-sha256',exact],capture_output=True,text=True)
        self.assertEqual(p.returncode,3,p.stderr); r=json.loads(p.stdout)
        self.assertEqual(r['status'],'HOLD_UNSUPPORTED_EMPTY33_WITNESS');self.assertFalse(r['browserExecuted'])

    def test_pinned_old50_markup_has_no_empty33_witness_before_browser(self):
        # This is the real tracked old page markup, not a generated page or browser result.
        self.unsupported(LEGACY_TEMPLATE,LEGACY_SHA)
        old=os.environ.get('QC33_EXISTING_LEGACY_HTML')
        if old:
            self.unsupported(pathlib.Path(old),OLD_HTML_SHA)

    def test_click_witness_requires_signed_rotor_and_stable_case_camera(self):
        end=self.end(self.start);qc.check_single_step(self.start,end,self.ref)
        for update, expected in [({'cameraWorld':[2]+I[1:]},'camera'),({'statorWorld':end['rotorWorld']},'stator'),
                                 ({'rotorWorld':self.case},'signed rotor'),
                                 ({'rotorWorld':qc.mul(self.case,self.ref['negativeFirst'])},'signed rotor'),
                                 ({'stationIndex':2},'placement'),({'lastOutcome':'rejected'},'accepted')]:
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(ValueError,expected):qc.check_single_step(self.start,dict(end,**update),self.ref)

    def test_bad_intent_must_not_commit_or_touch_matrices(self):
        stop=dict(self.start,requestSerial=1,lastOutcome='rejected',lastReason='foreign-trial')
        qc.check_reject(self.start,stop,'foreign-trial',self.ref)
        for change in ({'rotorWorld':self.end(self.start)['rotorWorld']},{'statorWorld':self.case[:3]+[1]+self.case[4:]},{'commitSerial':6},{'stationIndex':1},{'lastReason':'wrong-route'}):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):qc.check_reject(self.start,dict(stop,**change),'foreign-trial',self.ref)

    def test_wrong_proof_is_closed(self):
        with tempfile.TemporaryDirectory() as z:
            p=pathlib.Path(z)/'wrong.json';p.write_text('{}')
            with self.assertRaisesRegex(ValueError,'source identity'):qc.exact_proof(p)

if __name__=='__main__':unittest.main()
