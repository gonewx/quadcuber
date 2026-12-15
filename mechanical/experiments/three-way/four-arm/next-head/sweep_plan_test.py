"""Check scope, phase continuity, and model identities before using a gate."""
import unittest
import numpy as np
import sweep_plan as P

class PlanTests(unittest.TestCase):
    def test_command_set_and_turn_samples(self):
        motions=list(P.phases(12.9230706))
        names={m.name for m in motions}
        for arm in 'RLFB':
            for angle in (-180,-90,90,180):
                ph=next(x for x in motions if x.name==f"turn-{arm}-{angle:+}")
                self.assertIn(45/abs(angle),ph.times())
                self.assertEqual(ph.at(1).spins[(P.FACES[arm][0],P.FACES[arm][1])],P.FACES[arm][1]*angle)
        for n in ("load-in","approach-FB","grip-FB","tray-drop","return-lift","return-release",
                  "handoff-RL-grip","flip-X-+90","flip-Z-+90","air-R-+90"):
            self.assertIn(n,names)
    def test_origin_and_indices_for_each_layer(self):
        ph=next(f for f in P.phases(12.923) if f.name=='turn-R-+90')
        start={s.i:s.center for s in P.cubies(ph.at(0))}
        final={s.i:s.center for s in P.cubies(ph.at(1))}
        self.assertEqual(len(start),26)
        for i,x in start.items():
            if i[0]==1:
                self.assertTrue(np.allclose(final[i],[x[0],-x[2],x[1]]))
            else:
                self.assertTrue(np.allclose(final[i],x))
    def test_intended_rubber_only_target_cubie(self):
        loc=next(P.phases(12.923)).start
        loc.strokes={a:0. for a in P.ARMS};loc.rolls={a:0. for a in P.ARMS};loc.cube_pos=np.zeros(3)
        bodies={c.i:c for c in P.cubies(loc)}
        self.assertTrue(P.allowed_rubber('R','rubber',bodies[(1,-1,0)],loc))
        self.assertFalse(P.allowed_rubber('R','hard',bodies[(1,-1,0)],loc))
        self.assertFalse(P.allowed_rubber('R','rubber',bodies[(1,-1,1)],loc))

if __name__=="__main__":unittest.main()
