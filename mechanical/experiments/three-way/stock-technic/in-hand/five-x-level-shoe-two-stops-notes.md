# 单掌 X：436件平托双向硬限小样

**HOLD，未接回位弹性件、主动升降或力测。** 原始中央托柱承担既有托底职责且位置不改；未做实际分载，禁止撤柱、夹方试拧、整方翻转以及运行任何形式的自动解法。开关态和保护限仅为原厂实体几何，不是可生产成品。

## 原厂止挡，原厂孔

- **下挡**：每杯一根原厂41677键在同一固定X轴。有真实下承力位，但带力的受力链尚待实物。实际停挡顶部 Y=−36.4mm。平台−0.40mm未严格穿入，−0.41mm两杯原厂32316首次撞挡片，例如 `[30.0,-36.4,11.605254]`。下挡接触不代表托柱可以撤。
- **上挡**：每杯一根真实32523中央挡梁，配两枚单件6558长销，替换原同孔的2L短销，不叠加。真梁底 Y=−35.6mm；平台+.80mm未严格穿入，+.81mm原厂移动32140及3713首次撞上挡。此值是**机械上限试件**，绝非实际抬方命令或正常工作高度。曾加的半轴套在+.80先碰长销尾，那个438候选已否决，[原反例](five-x-level-shoe-two-stops-rejected-tip-gate.json)保留，不再出现在本MPD。
- [上下真实零件采样](five-x-level-shoe-two-stops-audit.json)与[四个高度的整掌逐名轴孔核对](five-x-level-shoe-two-stops-gate.json)分别证实：−.40/0/+.25/+.80各96个明确原厂配合，0未解释硬冲突；+.81不能走过去。+.25几何抬升的真实平面投影31.982–34.191mm²，不代表实物承压面积。
- [进退](five-x-level-shoe-two-stops-approach.json)仅将**托平台**放在下限−.40；方和原柱仍保持上位，新增全部零件对56mm方体X/Z±.5、Y[0,+.25]联合范围无硬穿，16个双X同/不同步数字站位同样无新增干涉。方体不准跟着机构下沉；负Y会碰真实中央帽和轴。两枚原横锁的实物、实际自停、重复性及防松都未验证。

[单个查看样点MPD](five-x-level-shoe-two-stops-inspection.mpd)：平台升+.25查看结构，不演示动作；436个审计实体内电机壳/轴拆分，LDraw原生根435。原中央柱8个实体位置原样、0层提交。连续运动、失力措置和承重不能由此推断。

## 重跑

按[平托430的源缓存](five-x-level-shoe-compact-notes.md#运行复算)准备原生数据。使用真实缓存、整机和运动测试在原项目目录执行；在环境切换后只重建临时原生JSON，不提交缓存。

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
T=$(mktemp -d)
node "$H/five-x-tolerant-a.cjs" "$PWD" > "$T/a2.json"
printf '{"parts":[]}\n' > "$T/empty.json"
for Y in -.41 -.4 0 .25 .79 .8 .81; do
  QC_LEVEL_RODS_OUTBOARD=1 node "$H/five-x-level-shoe-two-stops.cjs" "$PWD" "$Y" > "$T/coupon-$Y.json"
  node "$H/five-x-level-shoe-compact-two-stops.cjs" "$PWD" "$T/empty.json" "$T/coupon-$Y.json" > "$T/new-$Y.json"
done
python -B "$H/five-x-level-shoe-two-stops-audit.py" "$T/new--.41.json" "$T/new--.4.json" "$T/new-0.json" "$T/new-.25.json" "$T/new-.79.json" "$T/new-.8.json" "$T/new-.81.json" --output "$T/limits.json"
for Y in -.4 0 .25 .8; do
  python -B "$H/five-x-level-shoe-compact-assemble.py" "$T/a2.json" "$T/new-$Y.json" "$T/all-$Y.json" --two-stops
  python -B "$H/five-x-level-shoe-integrate-audit.py" "$T/all-$Y.json" --output "$T/audit-$Y.json"
done
python -B "$H/five-x-level-shoe-compact-gate.py" "$T/audit--.4.json" "$T/audit-0.json" "$T/audit-.25.json" "$T/audit-.8.json" --output "$T/gates.json"
python -B "$H/five-x-heel-approach.py" "$T/all--.4.json" --angle=0 --output "$T/approach.json"
python -B "$H/five-x-level-shoe-compact-export.py" "$T/all-.25.json" --output "$T/inspection.mpd"
node --max-old-space-size=4096 "$H/five-x-heel-native-display-check.cjs" "$T/inspection.mpd" 435 "$PWD"
```

只可在中央托柱保持原位的无电台架先验实际止挡接近、销/轴是否压入、支承是否原位。实际扭矩、回位预压、硬轴游隙与脱载动作需另外测量。下一设计关卡应让弹性件的两个真实支点都随**同一个旋转杯壳**走，不能把预压支在不旋转EV3机壳或固定手掌上；否则回位带会在整方旋转时产生额外位移。
