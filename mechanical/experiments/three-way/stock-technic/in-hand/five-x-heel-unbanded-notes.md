# 单掌 X：四铰鞋，无带检查版

**复核纠正：432 件无带版不可搭。** 正侧托鞋 `x-p-heel-1` 的原厂 3705 纵轴与原厂 3706 横轴在 `[48, -40, 16] mm` 正交共占实体。严格三角见证：`[50.309027, -42.309027, 15.5422743] mm`。它不是预期轴孔配合；原报告的方体/移动碰撞样点范围不足以发现此装配错误。以下保留取证姿态和历史样点，不可用于试装；不影响独立 V5 A2 与固定托柱负例。原厂短轴改版需重新证实两端留位与保持。

**实际可验的数字增量：四只原厂32316托鞋从固定改成转轴式。不是自动换手，不放行上电、承重接管、撤柱、翻方或拧层。** 冻结在同一V5 383件原模型之上的变体，中央台原位不改。本版没有回位带或视频中虚构的动力件。与 [V5 A2](five-x-tolerant-a.mpd) 共用两只X杯、真马达、双横锁与中央柱。

- 6L 3706鞋轴穿各两只15100的同轴真孔；6536钥匙头和真正的2780把轴转角传给32316，口部仍是原厂鞋。下置32140与原壳外43857搭桥，z±16/24是两根不同的Y向轴，不是上下两销假定同孔。87083提供一端硬肩，另一端固定和受力插拔仍未实测。
- [原生全件审计](five-x-heel-unbanded-audit.json)：Y=−0.25/0/+0.25mm所需鞋角约−3.03735°/0°/+1.249004°。X/Z各三档形成27个角点，18个非负档理想方对完整原生刚体没有严格三角入方，新增动体对固定体未见硬体冲突；没有证明样点之间、锁销路径、轴孔负载或新鞋硬支承转移。负Y档依旧被中央4个3713台帽、4个3708立轴等挡住，保留[具体零件与实三角见证](five-x-stand-belt-witness.json)。正Y可有气隙；不称中央柱反力或鞋承载数字。
- [逐0.1°硬体采样与早抬负例](five-x-heel-unbanded-stops.json)：四鞋增角 +3.8°时尚无机械硬入，+3.9°均与各自外侧43857严格相交，例 `[47.9604448,-28,12.4078651]`。**降低方向到−15°未发现明确硬挡，所以没有安全下限**。鞋已抬在+3.8°时，四组都进入联合方包络，不能像动画那样让它闭合；−2°只在该局部方体包络无穿入，尚未证明它有下止挡或能实际停留。保持托柱，没测重量分配、扭矩、刚度或防退出。
- [单个可旋转的 LDraw 检查姿态](five-x-heel-unbanded-inspection.mpd)：取 X+0.50/Y+0.25/Z−0.50 mm，鞋每组+1.249004°。数字面与力无关。431个渲染根；432个审计实体内 EV3 壳和轮轴拆分，MPD合用原厂99455根。仅存一个取证姿态。

## 从独立检出复算

以下在仓库根运行，若已有生成缓存也以明确原生来源重建；构建新写入的是独立检出的 viewer 缓存。要求 Node 和 Python/NumPy。

```sh
D=mechanical/experiments/three-way/stock-technic
H=$D/in-hand
T=$(mktemp -d)
python -B "$H/five-x-heel-assets.py" "$T/extra.mpd" --parts 87083
QC_EXTRA_MPD="$PWD/$D/turntable/correction/turntable-stock-integrated-study.mpd:$PWD/$H/five-x-direct-v4.mpd:$T/extra.mpd" \
  node --max-old-space-size=4096 mechanical/experiments/three-way/viewer/build-assets.cjs \
  32269.dat 3706.dat 6536.dat 15100.dat 6558.dat 42610.dat 32140.dat 87083.dat
node "$H/five-x-heel-unbanded.cjs" "$PWD" > "$T/inputs.json"
python -B "$H/five-x-heel-audit.py" "$T/inputs.json" --output "$T/audit.json"
python -B "$H/five-x-heel-stops.py" "$T/inputs.json" --output "$T/stops.json"
python -B "$H/five-x-heel-export.py" "$T/inputs.json" "$T/audit.json" --output "$T/inspection.mpd"
```

87083 4L止挡轴原生档 [Philippe Hurbain / LDraw CC BY 4.0](https://library.ldraw.org/parts/13103)，归档SHA256 `b6435818b290b50d14e8c7a235be48b2e6898080d1ac8cc818b90f32c0d0878f`。其余零件沿用仓库原件定义。预装带前应先证明拔下试件无误、下限捕获真实存在，且全流程用机器保持中央柱上位，不能以手持续替代支撑。
