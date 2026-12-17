'use strict';
// Read-only draft. A well-formed record is never physical authorization.
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const Q = require('../../core/cube3.js');
const FIXTURES = {
  'legal-a': 'd437beb6d344370f1bb5a4ec84f8c239f50483db7c3cd7c9b63a7437fbad533b',
  'legal-b': '4afc221add18778b8cfb968332f537f0070cdae321742f1a79526633f7ab1a9a',
};
const fixtureDir = path.resolve(__dirname, '../turntable/offline-trace/evidence');
const hash = s => createHash('sha256').update(s).digest('hex');
const isHash = x => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x);
const isId = x => typeof x === 'string' && x.trim().length > 0 && x === x.trim();
const integer = x => Number.isSafeInteger(x) && x >= 0;
const keys = (o, expected) => !!o && !Array.isArray(o)
  && Object.keys(o).sort().join(',') === expected;
const equalOri = (a, b) => [...Q.FACES].every(f => a[f] === b[f]);
const facelets = s => /^[URFDLB]{54}$/.test(typeof s === 'string' ? s : '')
  && Q.validateState(s).valid;
function orientation(o) {
  if (!keys(o, 'B,D,F,L,R,U')) throw Error('ORIENTATION_INVALID');
  try {
    return Q.orientationFromQuaternion(Q.orientationToQuaternion(o));
  } catch {
    throw Error('ORIENTATION_INVALID');
  }
}
function targetState(id) {
  const pin = FIXTURES[id];
  if (!pin) throw Error('UNKNOWN_CASE');
  const source = readFileSync(path.join(fixtureDir, id + '.facelets'), 'ascii');
  const value = source.replace(/\n$/, '');
  if (!facelets(value) || hash(value) !== pin) throw Error('FIXTURE_CHANGED');
  return value;
}
function rigidRotation({axis, q}) {
  if (!['X','Y','Z'].includes(axis) || ![-2,-1,1,2].includes(q))
    throw Error('INVALID_RIGID_COMMAND');
  const h = q * Math.PI / 4;
  const xyz = [...'XYZ'].map(a => a === axis ? Math.sin(h) : 0);
  return Q.orientationFromQuaternion([...xyz, Math.cos(h)]);
}
function audit(data) {
  let at = 'session', runs = [];
  const stop = reason => ({status:'HOLD', structurallyComplete:false, physicalAccept:false,
    commandsIssued:0, committedPhysicalFacelets:0, at, reason, runs:[]});
  const reject = condition => {if (condition) throw Error(condition);};
  const need = (truth, reason) => {if (!truth) reject(reason);};
  const refs = new Set(), digests = new Set(), runIds = new Set(),
    epochs = new Set(), cases = new Set();
  const exactKind = (kind, needed) => data.recordClass === 'synthetic'
    ? kind === 'synthetic' : kind === needed;
  function raw(x) {
    need(x && isId(x.id) && isHash(x.rawSha256), 'RAW_EVIDENCE_MISSING');
    need(!refs.has(x.id) && !digests.has(x.rawSha256), 'REPLAYED_RAW_EVIDENCE');
    refs.add(x.id); digests.add(x.rawSha256);
  }
  try {
    need(data && data.schema === 'quadcuber-e2e-observation/v0'
      && ['synthetic','bench_evidence'].includes(data.recordClass), 'UNSUPPORTED_OR_SIMULATION_RECORD');
    const C = data.context;
    need(C && ['four-arm','turntable','in-hand'].includes(C.variant)
      && [C.machineId,C.cubeId,C.clock,C.scanner,C.commandSource,C.motionSource].every(isId)
      && [C.buildSha256,C.firmwareSha256,C.calibrationSha256].every(isHash), 'SESSION_BINDING_MISSING');
    need(new Set([C.scanner,C.commandSource,C.motionSource]).size===3, 'COMMAND_ECHO_NOT_INDEPENDENT');
    need(keys(C.centerColors,'B,D,F,L,R,U') && Object.values(C.centerColors).every(isId)
      && new Set(Object.values(C.centerColors)).size===6, 'CENTER_COLOR_MAP_INVALID');
    orientation(C.initialWorldFaces);
    need(Array.isArray(data.runs) && data.runs.length === 2, 'EXACTLY_TWO_RUNS_REQUIRED');
    function scan(x, epoch, minMs, maxMs) {
      need(x && exactKind(x.source,'independent_scan') && x.channel === C.scanner
        && x.epoch === epoch && x.clock === C.clock && integer(x.ms)
        && x.ms > minMs && x.ms < maxMs && x.obscured === false
        && facelets(x.facelets), 'FRESH_LEGAL_UNOCCLUDED_SCAN_REQUIRED');
      raw(x);
      return {s:x.facelets, world:orientation(x.worldFaces), ms:x.ms};
    }
    let previousEnd = -1;
    for (const run of data.runs) {
      at = 'run';
      need(run && isId(run.id) && !runIds.has(run.id)
        && isId(run.epoch) && !epochs.has(run.epoch), 'RUN_OR_EPOCH_REUSED');
      at = run.id;
      need(Object.hasOwn(FIXTURES,run.case) && !cases.has(run.case), 'MISSING_OR_REPEATED_CASE');
      runIds.add(run.id); epochs.add(run.epoch); cases.add(run.case);
      need(run.machineId === C.machineId && run.buildSha256 === C.buildSha256
        && run.firmwareSha256 === C.firmwareSha256 && run.calibrationSha256 === C.calibrationSha256
        && run.cubeId === C.cubeId, 'MID_PAIR_MACHINE_OR_CUBE_CHANGED');
      const W = run.coverage;
      need(W && exactKind(W.source,'independent_motion') && W.channel === C.motionSource
        && W.epoch === run.epoch && W.clock === C.clock && integer(W.startMs)
        && integer(W.endMs) && W.startMs > previousEnd && W.startMs < W.endMs
        && W.gap === false && W.manualContact === false && W.fault === false && W.retry === false,
        'CONTINUOUS_NO_ASSISTANCE_EVIDENCE_MISSING');
      raw(W); previousEnd = W.endMs;
      let state = scan(run.initial, run.epoch, W.startMs - 1, W.endMs);
      need(equalOri(state.world,C.initialWorldFaces) && state.s===targetState(run.case)
        && state.s!==Q.SOLVED, 'WRONG_FIXED_START_OR_ORIENTATION');
      // The logged solver boundary carries only independently observed state + its scan reference.
      need(keys(run.solverInput,'facelets,inputScanId')
        && run.solverInput.facelets===state.s && run.solverInput.inputScanId===run.initial.id,
        'SOLVER_INPUT_NOT_JUST_THE_INDEPENDENT_SCAN');
      const list = run.steps;
      need(Array.isArray(list) && list.length && W.observedTransitions===list.length
        && W.dispatchedTransitions===list.length, 'MISSING_OR_EXTRA_TRANSITIONS');
      let layers = 0;
      for (let i=0;i<list.length;i++) {
        at = run.id+':'+i;
        const E=list[i], P=E?.proof;
        need(E && E.seq===i && E.source===C.commandSource && E.epoch===run.epoch
          && E.clock===C.clock && integer(E.startMs) && integer(E.endMs)
          && state.ms<E.startMs && E.startMs<E.endMs && E.endMs<W.endMs, 'SKIPPED_REPLAYED_OR_UNORDERED_COMMAND');
        raw(E);
        need(P && exactKind(P.source,'independent_motion') && P.channel===C.motionSource
          && P.epoch===run.epoch && P.clock===C.clock && P.seq===i && P.commandId===E.id
          && integer(P.startMs) && integer(P.endMs)
          && P.startMs>=state.ms && P.startMs<=E.startMs && P.endMs>=E.endMs && P.endMs<W.endMs,
          'NO_MATCHED_INDEPENDENT_MOTION_WITNESS');
        raw(P);
        const post=scan(E.after,run.epoch,P.endMs,W.endMs);
        if (E.kind==='layer') {
          const m=Q.parseMoves([E.move])[0];
          const q=m.endsWith('2')?2:m.endsWith("'")?-1:1;
          need(equalOri(state.world,post.world) && P.worldFace===state.world[m[0]]
            && (q===2?Math.abs(P.signedQuarter)===2:P.signedQuarter===q)
            && state.s!==post.s && post.s===Q.applyMove(state.s,m),
            'NOT_THE_SINGLE_INTENDED_LAYER');
          layers++;
        } else if (E.kind==='rigid') {
          const rotations = rigidRotation(E);
          const next=Object.fromEntries([...Q.FACES].map(f=>[f,rotations[state.world[f]]]));
          need(post.s===state.s && equalOri(post.world,next)
            && P.worldAxis===E.axis && P.signedQuarter===E.q, 'NOT_A_RIGID_TRANSFER');
        } else {
          reject('UNKNOWN_TRANSITION');
        }
        state=post;
      }
      at=run.id+':final';
      const final=scan(run.final,run.epoch,state.ms,W.endMs);
      need(layers>0 && final.s===Q.SOLVED && final.s===state.s
        && equalOri(final.world,state.world), 'INDEPENDENT_FINAL_SCAN_NOT_SOLVED_OR_NOT_RECONCILED');
      runs.push({case:run.case, layers, startSha256:hash(run.initial.facelets),
        finalSha256:hash(final.s)});
    }
    return {status:'HOLD',structurallyComplete:true,physicalAccept:false,commandsIssued:0,
      committedPhysicalFacelets:0, reason:data.recordClass==='synthetic'
        ? 'SYNTHETIC_RECORD_ONLY' : 'AUTHENTICITY_AND_MECHANICAL_EVIDENCE_REQUIRE_INDEPENDENT_REVIEW',runs};
  } catch (e) {
    return stop(e.message);
  }
}
module.exports={audit};
