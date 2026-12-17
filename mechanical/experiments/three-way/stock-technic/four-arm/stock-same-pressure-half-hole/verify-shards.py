"""Compare full audit stdout and repo evidence, without dropping any rows."""
from hashlib import sha256
import json
from pathlib import Path
import sys
here = Path(__file__).resolve().parent
def data(name): return json.loads((here / (name+'.json')).read_bytes())
expected = data('overview')
a, b = (data('fixtures-'+n) for n in ('1','2'))
assert a.keys() == b.keys()
if 'pairs' in a:
    pairs = a['pairs'] + b['pairs']
    expected['fixtures'] = dict(pairs)
    assert len(pairs) == len(expected['fixtures'])
else:
    expected['fixtures'] = a['list'] + b['list']
raw = sys.stdin.buffer.read()
assert sha256(raw).hexdigest() == '59c24d1f9941bdec28c0f41f58a1dbe9b1b9e5688dc77b193fae10b98cbea465'
assert json.loads(raw) == expected
print('Replayed all rows; true hardware and axial retention remain HOLD.')
