#!/usr/bin/env python3
"""Deterministic relative-position budget for an adjacent layer and a fixed gripper.

This bounds the two materials independently. It never declares real or simulated
whole-machine approval. Python 3 standard library only.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
from typing import Any

AXES = ('x', 'y', 'z')
SIDES = ('positive', 'negative')
MATERIALS = ('hard', 'rubber')
EVIDENCE = {'CAD', 'ASSUMED', 'MEASURED'}
Pair = tuple[float, float]


@dataclass
class Evidence:
    kinds: set[str] = field(default_factory=set)
    missing: list[str] = field(default_factory=list)

    def interval(self, data: Any, path: str) -> Pair | None:
        if data is None or (isinstance(data, dict) and data.get('range') is None):
            self.missing.append(path)
            return None
        if not isinstance(data, dict) or data.get('evidence') not in EVIDENCE:
            raise ValueError(f'{path}: 必须分开标注 CAD / ASSUMED / MEASURED')
        if not isinstance(data.get('ref'), str) or not data['ref'].strip():
            raise ValueError(f'{path}: ref 须注明来源、工况或假设')
        raw = data['range']
        if not isinstance(raw, list) or len(raw) != 2 or any(type(n) not in (float, int) or not math.isfinite(n) for n in raw):
            raise ValueError(f'{path}: range 必须是两个有限数字 [lo,hi]')
        lo, hi = (float(x) for x in raw)
        if lo > hi:
            raise ValueError(f'{path}: lo 大于 hi')
        self.kinds.add(data['evidence'])
        return lo, hi

    def add(self, terms: Any, path: str) -> Pair | None:
        if terms is None or terms == {}:
            self.missing.append(path)
            return None
        if not isinstance(terms, dict):
            raise ValueError(f'{path}: 逐项命名并提供区间')
        covered: set[str] = set()
        ranges = []
        for key, item in terms.items():
            current = self.interval(item, f'{path}.{key}')
            ranges.append(current)
            # Null placeholders may use labels until real provenance is entered.
            if current is None:
                continue
            covers = item.get('covers')
            if not isinstance(covers, list) or not covers or any(not isinstance(n, str) or not n.strip() for n in covers):
                raise ValueError(f'{path}.{key}: covers 需列已覆盖的物理来源')
            if len(set(covers)) != len(covers) or covered & set(covers):
                raise ValueError(f'{path}.{key}: 重复计入 {sorted(covered & set(covers)) or covers}')
            covered.update(covers)
        if any(n is None for n in ranges):
            return None
        return math.fsum(n[0] for n in ranges), math.fsum(n[1] for n in ranges)


def trig_extrema(sine: float, cosine: float, degrees: Pair) -> tuple[Pair, Pair]:
    """Min and max, each as (value, witnessing angle in degrees).
    Exact on the closed angular interval, including internal stationary points.
    """
    lo, hi = degrees
    phases = [lo, hi]
    alpha = math.degrees(math.atan2(sine, cosine))
    for turn in (alpha, alpha + 180):
        p = turn + 360 * math.ceil((lo - turn) / 360)
        if lo <= p <= hi:
            phases.append(p)
    vals = [(sine * math.sin(math.radians(t)) + cosine * math.cos(math.radians(t)), t) for t in phases]
    return min(vals, key=lambda p:p[0]), max(vals, key=lambda p:p[0])


def box_extrema(y: Pair, z: Pair, roll: Pair, output: str) -> tuple[tuple, tuple]:
    """Axis projection is affine in y,z at each fixed angle."""
    candidates = []
    for i in set(y):
        for j in set(z):
            c = (i, j) if output == 'z' else (-j, i)
            for v, t in trig_extrema(*c, roll):
                candidates.append((v, t, i, j))
    return min(candidates), max(candidates)


def distance_from_zero(item: Pair) -> float:
    lo, hi = item
    return max(0.0, lo, -hi)


def serial(values: Pair | None) -> list[float] | None:
    return [round(n, 7) for n in values] if values is not None else None


def close_result(
    boxes: list[dict], side: str, seam: Pair, radius: float, shifts: dict[str, Pair],
    roll: Pair, extra: Pair, radial_extra: Pair, target: float
) -> dict:
    accepted = []
    excluded = []
    high = side == 'positive'
    for b in boxes:
        low_y, high_y = box_extrema(b['y'], b['z'], roll, 'y')
        nearest = math.hypot(distance_from_zero((b['x'][0] + shifts['x'][0], b['x'][1] + shifts['x'][1])),
                             distance_from_zero((low_y[0] + shifts['y'][0], high_y[0] + shifts['y'][1])))
        # Stand-off by independent axis intervals is a conservative lower bound
        # on Euclidean distance, even if extrema occur at different times.
        if nearest - radial_extra[1] > radius + 1e-10:
            excluded.append({'box_id':b['id'],'min_radius_mm':round(nearest - radial_extra[1], 7)})
            continue
        lo_z, hi_z = box_extrema(b['y'], b['z'], roll, 'z')
        extreme = hi_z if high else lo_z
        side_out = (extreme[0] + shifts['z'][1]) if high else -(extreme[0] + shifts['z'][0])
        clearance = seam[0] - side_out - extra[1]
        accepted.append((clearance, b['id'], extreme, side_out, nearest))
    if not accepted:
        return {'status':'RADIAL_EXCLUDED','min_mm':None,'box_id':None,'roll_deg':None,'radial_excluded':excluded}
    clearance, identifier, ext, used, distance = min(accepted, key=lambda n:n[0])
    status = 'POTENTIAL_INTRUSION' if clearance < -1e-10 else 'BELOW_SCREEN_TARGET' if clearance <= 1e-10 or clearance < target - 1e-10 else 'ABOVE_SCREEN_TARGET'
    return {'status':status,'min_mm':round(clearance,7),'box_id':identifier,'roll_deg':round(ext[1],7),
            'local_corner_yz_mm':[ext[2],ext[3]],'side_directed_extent_mm':round(used,7),
            'seam_low_mm':seam[0], 'outward_bulge_high_mm':extra[1],
            'min_box_radius_mm':round(distance - radial_extra[1],7),'radial_excluded':excluded}


def evaluate(data: dict) -> dict:
    cube = data['cube']
    geometries = data['envelopes']
    cases = data['cases']
    if not isinstance(cases, list) or not cases:
        raise ValueError('cases 至少要一组可区分的加载方向/动作窗')
    identifiers = [x.get('id') for x in cases]
    if any(not isinstance(n, str) or not n.strip() for n in identifiers) or len(set(identifiers)) != len(identifiers):
        raise ValueError('case id 须为非空且互异的字符串')
    reported = []
    statuses = []
    targets = data.get('screen_target_mm')
    if not isinstance(targets, dict) or any(type(targets.get(k)) not in (int,float) or
            not math.isfinite(targets[k]) or targets[k] < 0 for k in MATERIALS):
        raise ValueError('screen_target_mm 应分别提供 hard/rubber 的非负筛查阈值')
    for case in cases:
        ident = case['id']
        base = Evidence()
        lengths = {k:base.interval(cube.get(k),f'cube.{k}') for k in ('x_size_mm','y_size_mm','seam_positive_mm','seam_negative_mm')}
        for k, v in lengths.items():
            if v is not None and v[0] <= 0:
                raise ValueError(f'{k}: 尺寸或到层缝距离须为正')
        dx = case.get('head_shift_mm') or {}
        shifts = {k:base.add(dx.get(k),f'{ident}.head_shift_mm.{k}') for k in AXES}
        angle = base.add(case.get('head_roll_deg'),f'{ident}.head_roll_deg')
        materials_out = {}
        geometry = geometries.get(case.get('geometry','baseline'))
        if geometry is None:
            raise ValueError(f'{ident}: 无对应夹头包络')
        radius = math.hypot(lengths['x_size_mm'][1],lengths['y_size_mm'][1])/2 if not base.missing else None
        evidence_kinds = set(base.kinds)
        all_missing = list(base.missing)
        for material in MATERIALS:
            ev = Evidence()
            raw_boxes = geometry.get(material)
            boxes = []
            ids = set()
            if not raw_boxes:
                ev.missing.append(f'envelopes.{case.get("geometry","baseline")}.{material}')
            for row in raw_boxes or []:
                box_id = row.get('id')
                if not isinstance(box_id, str) or not box_id.strip() or box_id in ids:
                    raise ValueError(f'{ident}.{material}: box id 必须非空且互异')
                ids.add(box_id)
                boxes.append({'id':box_id, **{
                    ax:ev.interval(row.get(ax+'_mm'),f'envelopes.{material}.{box_id}.{ax}_mm') for ax in AXES}})
            bulge = {s:(0.0,0.0) for s in SIDES}
            r_extra = (0.0,0.0)
            if material == 'rubber':
                for side in SIDES:
                    bulge[side] = ev.interval((case.get('rubber_extra_z_mm') or {}).get(side),f'{ident}.rubber_extra_z_mm.{side}')
                r_extra = ev.interval(case.get('rubber_extra_radial_mm'),f'{ident}.rubber_extra_radial_mm')
                if r_extra is not None and r_extra[0] < 0:
                    raise ValueError(f'{ident}.rubber_extra_radial_mm: 只填写非负外扩量')
            all_missing += ev.missing
            evidence_kinds |= ev.kinds
            if radius is None:
                continue
            if ev.missing:
                materials_out[material] = {s:{'status':'MISSING_INPUTS','min_mm':None,'box_id':None} for s in SIDES}
                continue
            for side in SIDES:
                if bulge[side][0] < 0:
                    raise ValueError(f'{ident}.rubber_extra_z_mm.{side}: 只填写非负外扩量，不用压缩假设抵销')
            materials_out[material] = {side:close_result(boxes,side,lengths[f'seam_{side}_mm'],radius,shifts,
                                                         angle,bulge[side],r_extra,targets[material])
                                       for side in SIDES}
        if all_missing: status='HOLD_MISSING_INPUTS'
        elif any(x['status']=='POTENTIAL_INTRUSION' for k in materials_out.values() for x in k.values()):
            status='HOLD_POTENTIAL_INTRUSION'
        elif any(x['status']=='BELOW_SCREEN_TARGET' for k in materials_out.values() for x in k.values()):
            status='HOLD_BELOW_SCREEN_TARGET'
        elif evidence_kinds != {'MEASURED'}: status='HOLD_UNMEASURED_MODEL'
        else: status='MEASURED_BOUNDS_SCREEN_ONLY'
        statuses.append(status)
        reported.append({'id':ident,'direction':case.get('direction'),'turn_deg':case.get('turn_deg'),'scope':case.get('scope'),
                         'conditions':case.get('conditions',{}),'status':status,'missing':all_missing,'confidence':sorted(evidence_kinds),
                         'radial_sweep_outer_mm':round(radius,7) if radius is not None else None,
                         'totals':{'head_shift_mm':{k:serial(v) for k,v in shifts.items()},'head_roll_deg':serial(angle)},
                         'materials':materials_out})
    order=['HOLD_MISSING_INPUTS','HOLD_POTENTIAL_INTRUSION','HOLD_BELOW_SCREEN_TARGET','HOLD_UNMEASURED_MODEL','MEASURED_BOUNDS_SCREEN_ONLY']
    return {'status':min(statuses,key=order.index),'physical_acceptance':False,
            'input_id':data.get('input_id'), 'screen_target_mm':targets,
            'model_scope':'Fixed orthogonal support head; adjacent layer contributes conservative full radial sweep, signed axial intervals are deterministic bounds. No force, stiffness, collision or motion certification.',
            'cases':reported}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('-o','--output',type=Path)
    arg=p.parse_args()
    report=evaluate(json.loads(arg.input.read_text(encoding='utf-8')))
    msg=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if arg.output:
        arg.output.write_text(msg, encoding='utf-8')
    else:
        print(msg,end='')


if __name__=='__main__':main()
