import copy,itertools,unittest
from baseline import apply,solved
from shared_case_gate import CASES,KINDS,OBS,check,register

APPROVAL='synthetic-approval-fixture'
def fixture():
 cases={k:{'scramble_moves':[m],'initial_URFDLB':apply(solved,m)}
        for k,m in zip(CASES,'RU')}
 reg={'approval_token':APPROVAL,'centers_URFDLB':list('URFDLB'),'cases':cases}
 d,_=register(reg,APPROVAL)
 rows=[{'mechanism':m,'case':c,'registration_sha256':d,'kind':'physical',
        'human_assisted':False,'restarted':False,'observed_initial_URFDLB':cases[c]['initial_URFDLB'],
        'observed_final_URFDLB':solved,'observed_moves':[cases[c]['scramble_moves'][0]+"'"],
        'observations':{k:f'synthetic:{m}:{c}:{k}' for k in OBS}}
       for m,c in itertools.product(KINDS,CASES)]
 return reg,rows

class TestEvidence(unittest.TestCase):
 def test_valid_only_evidence_shape(self):
  reg,rows=fixture()
  self.assertFalse(check(reg,rows,APPROVAL)['release_verified'])
 def test_wrong_approval(self):
  reg,rows=fixture()
  with self.assertRaisesRegex(ValueError,'approval'):
   check(reg,rows,'another-synthetic-approval')
 def test_false_ledgers(self):
  reg,rows=fixture()
  for key,val in [('kind','animation'),('human_assisted',True),('restarted',True),
                  ('observed_initial_URFDLB',solved),('registration_sha256','wrong'),
                  ('observed_moves',['F']),('observations',{s:'' for s in OBS})]:
   with self.subTest(key=key), self.assertRaises(ValueError):
    bad=copy.deepcopy(rows);bad[0][key]=val
    check(reg,bad,APPROVAL)
 def test_same_case_twice(self):
  reg,rows=fixture();reg['cases']['B']=reg['cases']['A']
  with self.assertRaisesRegex(ValueError,'distinct'):register(reg,APPROVAL)
 def test_trace_reuse(self):
  reg,rows=fixture();rows[1]['observations']['final']=rows[0]['observations']['final']
  with self.assertRaisesRegex(ValueError,'reused'):check(reg,rows,APPROVAL)
