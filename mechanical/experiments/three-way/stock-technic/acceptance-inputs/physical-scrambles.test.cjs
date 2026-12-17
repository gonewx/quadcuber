'use strict';
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const study = path.resolve(__dirname, '../..');
const Q = require(path.join(study, 'core/cube3.js'));
const evidence = path.join(study, 'stock-technic/turntable/offline-trace/evidence');
const digest = s => createHash('sha256').update(s).digest('hex');
const SOLVED = 'UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB';
const cases = [
  {
    id: 'legal-a',
    setup: "D' L2 D U F2 U B2 R2 B2 D' U' F' L2 F2 U R' U2 F2 R F L U",
    fileSha: 'adab19aecbab63a773e2027d06d0c23be2c297fb708be6b4170d931799c22a89',
    stateSha: 'd437beb6d344370f1bb5a4ec84f8c239f50483db7c3cd7c9b63a7437fbad533b',
  },
  {
    id: 'legal-b',
    setup: "R2 U' B2 D' R2 B2 U L2 F2 L2 D2 R2 D' R B L' B L U L F' R2",
    fileSha: '99b4b88c1abca1704cb602f9bd81f0b626d4e33619a244743b49ca390005b945',
    stateSha: '4afc221add18778b8cfb968332f537f0070cdae321742f1a79526633f7ab1a9a',
  },
];

function fixture(id, fileSha, stateSha) {
  const raw = readFileSync(path.join(evidence, id + '.facelets'));
  assert.equal(digest(raw), fileSha, id + ': original fixture bytes');
  assert.equal(raw.length, 55, id + ': 54 ASCII facelets + LF');
  const state = raw.subarray(0, 54).toString('ascii');
  assert.equal(raw[54], 10);
  assert.match(state, /^[URFDLB]{54}$/);
  assert.equal(digest(state), stateSha, id + ': canonical facelets');
  return state;
}
const inverse = moves => moves.slice().reverse().map(m => m.length === 1
  ? m + "'" : m[1] === "'" ? m[0] : m);

function independentlyReplay(setup, target) {
  const source = [
    'import json, runpy, sys',
    'oracle = runpy.run_path(sys.argv[1])',
    'x = json.load(sys.stdin)',
    'm = x["setup"].split()',
    'rev = [t[0] if t.endswith(chr(39)) else t if t.endswith("2") else t + chr(39) for t in reversed(m)]',
    'print(json.dumps([oracle["apply"](oracle["SOLVED"], m), oracle["apply"](x["target"], rev)]))',
  ].join('\n');
  const run = spawnSync('python3', ['-I', '-B', '-c', source,
    path.join(study, 'qa/facelets_oracle.py')], {
    input: JSON.stringify({ setup, target }), encoding: 'utf8', timeout: 10000,
  });
  if (run.error) throw run.error;
  assert.equal(run.status, 0, run.stderr);
  return JSON.parse(run.stdout);
}

for (const c of cases) {
  test(c.id + ': setup and inverse match the pinned state in JS and the independent oracle', t => {
    const expected = fixture(c.id, c.fileSha, c.stateSha);
    const legal = Q.validateState(expected);
    assert.equal(Q.FACES, 'URFDLB');
    assert.equal(Q.SOLVED, SOLVED);
    assert.equal(legal.valid, true, legal.reason);
    assert.equal(legal.state, expected);
    assert.notEqual(expected, SOLVED);
    const moves = Q.parseMoves(c.setup);
    assert.equal(Q.fromMoves(moves), expected, 'setup reproduced the wrong 54 facelets');
    assert.equal(Q.applyMoves(expected, inverse(moves)), SOLVED, 'inverse did not restore 54 facelets');
    assert.deepEqual(independentlyReplay(c.setup, expected), [expected, SOLVED]);
    t.diagnostic('Setup only: ' + c.setup);
    t.diagnostic('URFDLB: ' + expected.match(/.{9}/g).join(' '));
    t.diagnostic('ASCII 54-facelet SHA256: ' + c.stateSha);
  });
}

test('A and B setup cannot be interchanged or mistaken for each other’s inverse', () => {
  const [a, b] = cases;
  const [sa, sb] = cases.map(c => fixture(c.id, c.fileSha, c.stateSha));
  assert.notEqual(sa, sb);
  assert.notEqual(a.setup, b.setup);
  assert.notEqual(Q.fromMoves(inverse(Q.parseMoves(a.setup))), sb);
  assert.notEqual(Q.fromMoves(inverse(Q.parseMoves(b.setup))), sa);
  assert.notEqual(Q.applyMoves(sa, inverse(Q.parseMoves(b.setup))), SOLVED);
  assert.notEqual(Q.applyMoves(sb, inverse(Q.parseMoves(a.setup))), SOLVED);
});

test('existing single flipped-edge control is rejected despite correct color counts and centers', () => {
  const illegal = fixture('illegal-flipped-edge',
    'b38f749c868f1ea8e6632d730cad6d881c23b110892ba32ebd1d9605013c1f83',
    '6b7cace65b59dff6b172a72932da9f3066f90034e90ae331bd3cba90663e35af');
  const swapped = [...SOLVED]; // U6/R2 are the two stickers of the same UR edge.
  [swapped[5], swapped[10]] = [swapped[10], swapped[5]];
  assert.equal(illegal, swapped.join(''));
  const result = Q.validateState(illegal);
  assert.equal(result.valid, false);
  assert.match(result.reason, /棱.*翻/);
  assert.throws(() => Q.applyMoves(illegal, []), /棱.*翻/);
});
