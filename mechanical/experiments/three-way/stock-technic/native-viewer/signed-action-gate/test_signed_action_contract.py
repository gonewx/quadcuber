import hashlib,json,math,os,subprocess,sys,unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent

class Contracts(unittest.TestCase):
    def tool(self):
        p=HERE/'signed_action_contract.py';self.assertTrue(p.is_file(),'signed-action draft source missing')
        import importlib.util
        s=importlib.util.spec_from_file_location('contract',p); m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
        return m

    def test_actual_ledger_refuses_every_signed_action_without_browser(self):
        self.tool()
        pe=os.environ.get('QC_SIGNED_ACTUAL_LEDGER',str(HERE.parent/'exact-motion-coverage'/'actual-coverage.json'))
        p=subprocess.run([sys.executable,'-B',str(HERE/'signed_action_contract.py'),'--current-coverage',pe],capture_output=True,text=True)
        self.assertEqual(p.returncode,3,p.stderr);a=json.loads(p.stdout)
        self.assertEqual(a['status'],'HOLD_NO_APPROVED_SIGNED_ACTION_GROUP')
        self.assertFalse(a['browserExecuted']);self.assertFalse(a['webGLVerified']);self.assertEqual(a['blockedSignedRows'],32)
        self.assertEqual(a['blockedByCase'],{'r8':8,'palm':12,'table':12})

    def test_group_scope_and_same_source_identity(self):
        m=self.tool(); h='ab'*32; v='bc'*32
        f={'mechanism':'unit-only','revision':'fixture-git','artifactSHA256':h,'geometryRootSHA256':h,
           'geometryClosureSHA256':v,'scope':'complete-installed-mechanism','actionType':'layer','actionId':'D+90',
           'signedDegrees':90,'jointPath':'fixed/motor/moving','fixedParentPath':'fixed/motor','axisParent':[0.,0.,1.],
           'fixedAnchorIds':['baseA','baseB'],'movingIds':['drive','jaw'],'witnessIds':['integral-native-corner','axis-readback'],
           'sourceKeys':['before','signed-interior','after'],'sourceActionSHA256':v}
        s=dict(f,declaredGroupSHA256=m.group_digest(f)); live={'artifactSHA256':h,'geometryRootSHA256':h,'geometryClosureSHA256':v}
        m.require_group(f,s,live)
        with self.assertRaisesRegex(ValueError,'incomplete'):
            m.require_group(dict(f,scope='unloaded-local'),s,live)
        with self.assertRaisesRegex(ValueError,'loaded geometry'):
            m.require_group(f,s,dict(live,geometryClosureSHA256=h))
        with self.assertRaisesRegex(ValueError,'does not match'):
            m.require_group(f,dict(s,actionId='D-90',signedDegrees=-90),live)

    def test_equal_half_endpoints_do_not_prove_signed_path(self):
        m=self.tool()
        def rz(n):
            c,s=math.cos(math.radians(n)),math.sin(math.radians(n));return [c,-s,0,s,c,0,0,0,1]
        mat=[rz(a) for a in [0,-45,-90,-135,-180]]
        self.assertEqual(m.require_signed_local_steps([0,0,1],-180,mat),[-45.,-90.,-135.,-180.])
        with self.assertRaisesRegex(ValueError,'wrong signed'):
            m.require_signed_local_steps([0,0,1],180,mat)
        with self.assertRaisesRegex(ValueError,'checkpoints'):
            m.require_signed_local_steps([0,0,1],-180,[mat[0],mat[-1]])
        with self.assertRaisesRegex(ValueError,'wrong signed'):
            m.require_signed_local_steps([0,0,1],90,[rz(0)]*3)

    def test_two_distinct_views_required_and_camera_only_must_fail(self):
        m=self.tool()
        eye=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,5,1]
        side=[0,0,-1,0,0,1,0,0,1,0,0,0,5,0,0,1]
        group='ef'*32
        moved=[0,1,0,0,-1,0,0,0,0,0,1,0,0,0,5,1]
        v=dict(selectedGroupSHA256=group,canvasWebGL2=True,fixedAnchorsStable=True,
               cameraBefore=eye,cameraAfter=eye,projectionBefore=eye,projectionAfter=eye,
               beforeJointLocal=eye,finalJointLocal=moved,testedBodyId='actual-cup',signedBodyId='actual-cup',
               nativeMovingROIPixelsChanged=True,witnessPresentAtBeforeAndFinal=True,
               beforeCanvasSHA256='ca'*32,afterCanvasSHA256='de'*32)
        w=dict(v,cameraBefore=side,cameraAfter=side)
        m.require_two_views(eye,moved,group,'actual-cup',[v,w])
        with self.assertRaisesRegex(ValueError,'not independent'):
            m.require_two_views(eye,moved,group,'actual-cup',[v,v.copy()])
        with self.assertRaisesRegex(ValueError,'camera moved'):
            m.require_two_views(eye,moved,group,'actual-cup',[v,dict(w,cameraAfter=eye)])
        with self.assertRaisesRegex(ValueError,'moving native feature'):
            m.require_two_views(eye,moved,group,'actual-cup',[v,dict(w,nativeMovingROIPixelsChanged=False)])
        with self.assertRaisesRegex(ValueError,'before joint'):
            m.require_two_views(eye,moved,group,'actual-cup',[v,dict(w,beforeJointLocal=moved)])
        with self.assertRaisesRegex(ValueError,'wrong observed'):
            m.require_two_views(eye,moved,group,'actual-cup',[v,dict(w,testedBodyId='unrelated',signedBodyId='unrelated')])

if __name__=='__main__':unittest.main()
