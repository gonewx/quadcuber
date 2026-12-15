#!/usr/bin/env python3
"""Independent load/fit gates for the bridge-tip mechanical concept. No hardware control."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

TIERS={'CAD','ASSUMED','MEASURED'}


def summary(data):
    return [round(x,7) for x in data] if data is not None else None


class Values:
    def __init__(self):
        self.scan=set()
        self.missing=[]

    def get(self, data, key, low=None, high=None):
        item=(data or {}).get(key)
        if item is None or (isinstance(item,dict) and item.get('range') is None):
            self.missing.append(key)
            return None
        if not isinstance(item,dict) or item.get('evidence') not in TIERS or not isinstance(item.get('ref'),str) or not item['ref'].strip():
            raise ValueError(f'{key}: 明确填写 evidence 与来源/工况 ref')
        q=item['range']
        if not isinstance(q,list) or len(q)!=2 or any(type(x) not in [float,int] or not math.isfinite(x) for x in q):
            raise ValueError(f'{key}: range 必须是两个有限数值')
        a,b=map(float,q)
        if a>b or (low is not None and a<low) or (high is not None and b>high):
            raise ValueError(f'{key}: 区间端点、单位或允许范围有误')
        self.scan.add(item['evidence'])
        return a,b

    def contact(self,item):
        field=(item or {}).get('in_contact')
        key=f"{item['id']}.in_contact"
        if not field or field.get('state') in (None,'unknown'):
            self.missing.append(key)
            return 'unknown'
        if field.get('state') not in ('yes','no') or field.get('evidence') not in TIERS or not isinstance(field.get('ref'),str) or not field['ref'].strip():
            raise ValueError(f'{key}: 必须 yes/no/unknown 并记录来源')
        self.scan.add(field['evidence'])
        return field['state']


def maxabs(r):
    return max(abs(x) for x in r)


def measured(item):
    return item is not None and isinstance(item,dict) and item.get('range') is not None


def displacements(case, vals):
    """Displacement and roll share the same loaded datum as the sweep calculation."""
    f=case.get('flex') or {}
    m=measured(f.get('direct_tip_displacement_mm'))
    compose=any(measured(f.get(k)) for k in ('side_force_N','tip_stiffness_N_per_mm','free_shift_mm'))
    if m and compose:
        raise ValueError('直接实测的端部合成位移不可同时与该工况的刚度／松旷分项叠加')
    unc=vals.get(f,'axial_play_mm')
    roll=vals.get(f,'direct_roll_deg')
    if m:
        tip=vals.get(f,'direct_tip_displacement_mm')
    elif compose:
        force=vals.get(f,'side_force_N')
        k=vals.get(f,'tip_stiffness_N_per_mm',1e-9)
        play=vals.get(f,'free_shift_mm')
        if None in (force,k,play):
            tip=None
        else:
            bounded=[x/y for x in force for y in k]
            tip=min(bounded)+play[0],max(bounded)+play[1]
    else:
        vals.missing.append('flex.direct_tip_displacement_mm_or_loaded_composition')
        tip=None
    return {'relative_tip_displacement_mm':summary(tip),'unused_axial_play_record_mm':summary(unc),
            'support_angular_deviation_deg':summary(roll),
            'budget_mode':'direct_DO_NOT_ADD_AXIAL_PLAY_AGAIN' if m else 'signed_composition_without_RSS' if compose else 'missing'}


def limits(l):
    required=('hardware_width_mm','tread_width_mm','hard_clearance_target_mm','rubber_clearance_target_mm',
              'tip_displacement_budget_mm','roll_budget_deg','axial_play_budget_mm','load_factor')
    if not isinstance(l,dict):
        raise ValueError('limits 需填写候选几何要求和力放大系数')
    for k in required:
        v=l.get(k)
        if type(v) not in (int,float) or not math.isfinite(v) or v<=0:
            raise ValueError(f'limits.{k}: 应为正的有限数字')
    if l['load_factor']<1:
        raise ValueError('load factor 不能低于1')
    return l


def evaluate(data):
    ll=limits(data['limits'])
    cases=data.get('cases')
    if not isinstance(cases,list) or not cases:raise ValueError('cases 需含至少一个具体动作方向')
    used=set(); result=[]
    for case in cases:
        i=case.get('id')
        if not isinstance(i,str) or not i.strip() or i in used:raise ValueError('case ID 须互异且非空')
        used.add(i)
        v=Values()
        w=v.get(case,'weight_along_slip_N')
        t=v.get(case,'scene_torque_Nm')
        hard=v.get(case,'critical_hardware_width_mm',0)
        tread=v.get(case,'critical_tread_width_mm',0)
        g1=v.get(case,'loaded_hard_margin_mm')
        g2=v.get(case,'loaded_tread_margin_mm')
        flex=displacements(case,v)
        issues=[]
        if hard and hard[1]>ll['hardware_width_mm']:issues.append('hardware_width')
        if tread and tread[1]>ll['tread_width_mm']:issues.append('tread_width')
        if g1 and g1[0]<ll['hard_clearance_target_mm']:issues.append('hard_margin')
        if g2 and g2[0]<ll['rubber_clearance_target_mm']:issues.append('tread_margin')
        if flex['relative_tip_displacement_mm'] and maxabs(flex['relative_tip_displacement_mm'])>ll['tip_displacement_budget_mm']:issues.append('tip_deflection')
        if flex['support_angular_deviation_deg'] and maxabs(flex['support_angular_deviation_deg'])>ll['roll_budget_deg']:issues.append('angle_budget')
        if flex['unused_axial_play_record_mm'] and maxabs(flex['unused_axial_play_record_mm'])>ll['axial_play_budget_mm']:issues.append('axial_play_budget')
        contact_rows=[]; lost=False
        contacts=case.get('contacts')
        minimum=case.get('min_contacts')
        if type(minimum) is not int or minimum<2 or not isinstance(contacts,list):
            raise ValueError(f'{i}: min_contacts 须为至少2，独立列每个受力接触')
        if len(contacts)<minimum:lost=True
        ids=set(); max_share={'weight':[],'torque':[]}
        for c in contacts:
            cid=c.get('id')
            if not isinstance(cid,str) or not cid.strip() or cid in ids:raise ValueError(f'{i}: 垫片ID不唯一')
            ids.add(cid)
            local=Values()
            state=local.contact(c)
            if state=='no':lost=True
            weight_share=local.get(c,'weight_share',0,1)
            torque_share=local.get(c,'torque_share',0,1)
            for k,f in [('weight',weight_share),('torque',torque_share)]:
                if f:max_share[k].append(f[1])
            ac=local.get(c,'lever_m',1e-9)
            uw=local.get(c,'mu_along_weight',1e-9)
            ut=local.get(c,'mu_along_tangent',1e-9)
            n=local.get(c,'normal_N',0)
            nmax=local.get(c,'max_normal_without_damage_or_envelope_loss_N',1e-9)
            lock=local.get(c,'shoe_combined_lock_proof_N',1e-9)
            extract=local.get(c,'extraction_demand_N')
            pull=local.get(c,'extraction_proof_N',1e-9)
            arm_torque=local.get(c,'root_reaction_torque_Nm')
            root_proof=local.get(c,'root_reaction_proof_Nm',1e-9)
            v.missing.extend(f'contacts.{cid}.{k}' if not k.startswith(cid+'.') else f'contacts.{k}' for k in local.missing)
            v.scan |= local.scan
            hold={'id':cid,'in_contact':state,'missing':local.missing,'issues':[], 'normal_needed_N':None,
                  'weight_demand_N':None,'turn_tangent_demand_N':None}
            q=(w,t,weight_share,torque_share,ac,uw,ut,n,nmax,lock,extract,pull,arm_torque,root_proof)
            if not local.missing and all(x is not None for x in q) and state=='yes':
                factor=ll['load_factor']
                load_i=factor*maxabs(w)*weight_share[1]
                tangent_i=factor*maxabs(t)*torque_share[1]/ac[0]
                # Both loads spend the same friction traction; no orthogonal
                # RSS reduction is assumed. Separate directional friction minima.
                n_req=load_i/uw[0]+tangent_i/ut[0]
                issue=hold['issues']
                if n[0]+1e-10<n_req:issue.append('preload_below_combined_friction_requirement')
                if n[1]>nmax[0]+1e-10:issue.append('preload_above_verified_cube_or_tread_limit')
                if n_req>nmax[0]+1e-10:issue.append('no_feasible_normal_force_window')
                if load_i+tangent_i>lock[0]+1e-10:issue.append('shoe_lock_proof_low')
                if factor*maxabs(extract)>pull[0]+1e-10:issue.append('pullout_proof_low')
                if factor*maxabs(arm_torque)>root_proof[0]+1e-10:issue.append('root_reaction_proof_low')
                issues.extend(f'{cid}:{k}' for k in issue)
                hold.update({'normal_needed_N':round(n_req,7),'weight_demand_N':round(load_i,7),
                             'turn_tangent_demand_N':round(tangent_i,7),'minimum_offered_N':n[0],
                             'normal_safe_upper_N':nmax[0], 'conservative_combined_shoe_force_N':round(load_i+tangent_i,7),
                             'traction_utilization_high':None if n[0]==0 else round(n_req/n[0],7)})
            contact_rows.append(hold)
        for k, d in [('weight',w),('torque',t)]:
            if d and maxabs(d)>0 and len(max_share[k])==len(contacts) and len(contacts)>=minimum and math.fsum(max_share[k])<1-1e-9:
                raise ValueError(f'{i}.{k}_share 上界之和不足1，未覆盖全部作用力')
        if lost:status='HOLD_CONTACT_LOST'
        elif v.missing:status='HOLD_MISSING_INPUT'
        elif issues:status='HOLD_BUDGET_OVERLOAD'
        elif v.scan!={'MEASURED'}:status='HOLD_UNMEASURED_SCREEN'
        else:status='MEASURED_BUDGET_ONLY_NOT_RELEASED'
        result.append({'id':i,'motion':case.get('motion'),'direction':case.get('direction'),'actuator_power':case.get('actuator_power'),
                       'status':status,'missing':v.missing,'evidence_tiers':sorted(v.scan),'issues':issues,
                       'flex':flex,'weight_along_slip_N':summary(w),'scene_torque_Nm':summary(t),
                       'critical_hardware_width_mm':summary(hard),'critical_tread_width_mm':summary(tread),
                       'loaded_hard_margin_mm':summary(g1),'loaded_tread_margin_mm':summary(g2),
                       'contacts':contact_rows})
    order=['HOLD_CONTACT_LOST','HOLD_MISSING_INPUT','HOLD_BUDGET_OVERLOAD','HOLD_UNMEASURED_SCREEN','MEASURED_BUDGET_ONLY_NOT_RELEASED']
    return {'id':data.get('id'),'status':min((x['status'] for x in result),key=order.index),
            'physical_acceptance':False,'force_direction_convention':'right-handed support X; signed load/torque intervals per motion; worst magnitude per contact; sharing upper bounds never assumed equal',
            'limits':ll, 'cases':result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('-o','--out',type=Path)
    args=p.parse_args()
    jd=json.dumps(evaluate(json.loads(args.input.read_text(encoding='utf-8'))),indent=2,ensure_ascii=False)+'\n'
    if args.out:args.out.write_text(jd,encoding='utf-8')
    else:print(jd,end='')


if __name__=='__main__':main()
