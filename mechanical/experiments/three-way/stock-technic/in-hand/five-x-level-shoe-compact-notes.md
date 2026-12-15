# 单掌：已接 A2 的水平抬鞋几何样本（430 刚体件）

**HOLD。模型未人工带载装配；无驱动/力/限位闭环，不降托柱、不拧层、不称能连续解方。** 这是另一种430件，不是前版430浅停单铰鞋。维持同一原厂件魔方掌和中央台位置。

## 已实证的差别

1. 先以[36件原厂四连杆](five-x-level-shoe-notes.md)验证平托面；第一次接掌的上横梁实际撞**转环18938/底环18939**，实例 `[67.6,-21.4721624,16]`，不是夹紧过量或动画观感，保留[被拒整合审计](five-x-level-shoe-integrate-0.json)。
2. 现在同一X杯依靠两条不同X位置的原厂32523作为16mm连杆，用一枚6558穿左右32316鞋和真实钥匙连接件。取消会撞18938的两根上横条。用两个已有、不同高度的原厂X轴和一个薄轴孔41677锁固定杯壳端，而不是靠单个圆孔摩擦。换掉镜像对应的半轴套，不留两刚体同孔；见[镜像轴套冲突反例](five-x-level-shoe-compact-rejected-mirror-keeper.json)。
3. [逐名轴孔与原生网格审计](five-x-level-shoe-compact-gate.json)三个高度每档都有80条明确的原厂轴孔/套座接口，0未解释严交。Y=0和+.25mm的18个理想方姿态完整掌体不入方；在+.25mm鞋仍水平，每只平面投影31.982–34.191mm²。几何Z漂移约0.001953mm。单铰鞋在同高度调接触时0平面面积的反例仍保留，不能把这次CAD面积换成真实接触压力。
4. [进退复算](five-x-level-shoe-compact-lowered-platform-approach.json)把**仅平台**降低0.25mm，中央台仍固定、魔方没有随降。新增件对 X/Z ±.5 mm、Y[0,+.25]理想方体并集0严格穿入，X两杯16个同步/不同步离散位置对固定掌/对侧0新增严交。**若方体也降到Y−0.25mm，仍是每姿态8个中央柱实际帽/立轴三角严格入方。** 两种测试不是同一假设。

[单个真原生MPD](five-x-level-shoe-compact-inspection.mpd)选择平台/方体共同+.25mm数字检视姿态，实体壳/轴分析拆分时430、真实展示429根；[离线](five-x-level-shoe-compact-display.json)用原项目LDrawLoader载入566734真实三角，0网络，8个原柱帽和立轴的实体位姿不变、0层提交。只交一帧，内含244原厂定义。

## 仍需的机械门

需要一套实际挂在同一掌上的预压/驱动和正上下限，确保接完两机械横锁才由低位抬升，托柱仍在原硬支撑位置，随后读取/测量反力、销脱出、反向游隙、冲击和实际魔方转层扭矩。试件未测真实马达负载、曲柄或重力回落。未实测前不把均分重量、受压摩擦或仿真负值当接管，不能只凭同色贴纸说可解。调高到+.25会允许四托柱失去反力，这要被实物检测否决，不能靠允许上位来假装中央柱仍承担重量。

## 运行复算

先在独立检出按[原厂缓存命令](five-x-heel-unbanded-notes.md#从独立检出复算)装好A2原生零件。原生大文件只用作临时输入不入仓，以下从仓库根运行：

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
T=$(mktemp -d)
node "$H/five-x-tolerant-a.cjs" "$PWD" > "$T/A2.json"
printf '{"parts":[]}\n' > "$T/empty.json"
for Y in 0 .25 -.25; do
  QC_LEVEL_RODS_OUTBOARD=1 node "$H/five-x-level-shoe-compact.cjs" "$PWD" "$Y" > "$T/coupon-$Y.json"
  node "$H/five-x-level-shoe-compact-integrate.cjs" "$PWD" "$T/empty.json" "$T/coupon-$Y.json" > "$T/new-$Y.json"
  python -B "$H/five-x-level-shoe-compact-assemble.py" "$T/A2.json" "$T/new-$Y.json" "$T/all-$Y.json"
  python -B "$H/five-x-level-shoe-integrate-audit.py" "$T/all-$Y.json" --output "$T/audit-$Y.json"
done
python -B "$H/five-x-level-shoe-compact-gate.py" "$T/audit-0.json" "$T/audit-.25.json" "$T/audit--.25.json" --output "$T/gate.json"
python -B "$H/five-x-heel-approach.py" "$T/all--.25.json" --angle=0 --output "$T/loaded-position-approach.json"
python -B "$H/five-x-level-shoe-compact-export.py" "$T/all-.25.json" --output "$T/inspection.mpd"
node --max-old-space-size=4096 "$H/five-x-heel-native-display-check.cjs" "$T/inspection.mpd" 429 "$PWD"
```

进退脚本的`--angle=0`只表示「检查时不再另加旧铰鞋旋转」。输入的原厂网格已经真实变换为降低了0.25mm的平行四连杆状态，不是没有降低平台。原柱仍上位。
