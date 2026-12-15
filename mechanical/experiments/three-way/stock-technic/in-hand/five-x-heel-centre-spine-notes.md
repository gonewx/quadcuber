# 单掌 X：430件双向硬挡与浅停车小样（不带电）

**当前只放行数字几何审查。** 这是同一V5单掌的机械限位增量，不是可解方或实物承力。仍保持原8个柱帽/轴零位、两机械横锁、无层提交。原432/476证据不能搭；428虽有机械止挡，但深停车撞方。

## 两件短梁解决深挡不能进方的问题

在两杯各加一根 **32523 真3L**，跨同一杯的左右托鞋。每根用两枚**原厂6558长销替掉短2780**，同一孔只有一枚贯穿销；每枚保留上端面与旧位一致（Y=−12mm），向下多8mm至−36mm，X/Z范围匹配原孔。三孔中心用真实8mm栅格，两个有效销同一间距8mm。详见[原有三个夹层孔位对照](five-x-heel-centre-spine-pins.json)（原杯芯/转环孔与旧销原来已接触；轴孔插入力和实际压配未测）。

- **负方向（进方端）**：四鞋−1.9°未见新硬相交，−2.0°首次在实际32316鞋和32523挡梁相交。正X/Z实例点 `[46.6558484,-28.7479774,4.0]`。这不是精确实物角度，而是0.1°离散上下括号。
- **正方向（回升端）**：+3.8°清/+3.9°首严碰真实43857。提前抬鞋到+3.8°呈现4个进入方体的明确反例，禁止在进方时抬鞋。
- **浅停车试验**：固定−1.9°数学姿态，真实新增件对56mm理想方X/Z±0.5mm、Y∈[0,+0.25]闭合联合体无严格交叠；四鞋组对理想方底最小数学裕量约 **0.1525mm**。16个不同步及同步X站位，对固定掌和对侧新增件均无严格交叠。此非连续全机扫掠、公差预算、零位校准或实际可重复停车。
- **联动检查未交接**：18个Y≥0角点没有方或动体硬侵入。负Y依旧有中央柱严穿，且预计需要的−3.037°也已越过新下挡。不能降低托柱来消除这条负证；Y+.25有可能让方底架空，反力未知。

## 下一台架门

先断电、空载，检查实物能否装入两枚长销并避开原转环，四鞋是否松手自然落向浅挡，不把铰链摩擦当刹车。确认托柱原有接触和两锁才允许继续无电检查；任何鞋滞留高位或中央托柱接触改变都应暂停，不靠手托。尚无回位带或自动抬鞋/停位锁，也没有测试反力、扭矩、冲击、掉方或供电；不能装电验证解乱方。

## 复算与可视化

[27角点/零件](five-x-heel-centre-spine-true-audit.json)、[正反真实止挡](five-x-heel-centre-spine-true-stops.json)、[16位停车进退](five-x-heel-centre-spine-true-approach.json)、[单帧原生MPD](five-x-heel-centre-spine-inspection.mpd)，后者仅取 +0.5/+0.25/−0.5mm 的检视姿态，不作运行影像。429个原生渲染根；数字模型拆分EV3壳/轴后430实体。历史未授权电机动作。

复用[原厂缓存重建](five-x-heel-unbanded-notes.md#从独立检出复算)：

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
T=$(mktemp -d)
node "$H/five-x-heel-short-stop.cjs" "$PWD" > "$T/base.json"
node "$H/five-x-heel-centre-spine-stop.cjs" "$PWD" > "$T/new.json"
python -B "$H/five-x-heel-centre-spine-pins.py" "$T/base.json" "$T/new.json" --output "$T/pins.json"
python -B "$H/five-x-heel-audit.py" "$T/new.json" --output "$T/audit.json"
python -B "$H/five-x-heel-stops.py" "$T/new.json" --limit 35 --output "$T/stops.json"
python -B "$H/five-x-heel-approach.py" "$T/new.json" --angle=-1.9 --output "$T/approach.json"
python -B "$H/five-x-heel-export.py" "$T/new.json" "$T/audit.json" --output "$T/inspection.mpd"
node --max-old-space-size=4096 "$H/five-x-heel-native-display-check.cjs" "$T/inspection.mpd" 429 "$PWD"
```


### 平面接触与承重不是同一结论
[原厂实体投影](five-x-heel-centre-spine-contact.json)显示：理想 Y=0 时每只鞋平顶重叠约 31.98–34.19 mm²；Y=+0.25 mm 时，四中央帽各有 0.25 mm 几何气隙，要够到方底须把鞋转到约 +1.249°，严格平面重叠为 **0**，仅边/点接触。0.05 mm 内的皮面投影只是近面，不能当承力面积。继续独立验证平动托鞋、支柱反力及弹性预载，不以加大夹力或撤中柱补偿。用同一 `$T/new.json` 执行 `python -B "$H/five-x-heel-centre-spine-contact.py" "$T/new.json" --output "$T/contact.json"`。
