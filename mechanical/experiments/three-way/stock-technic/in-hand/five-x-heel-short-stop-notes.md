# 单掌 X：428件无带、两端角挡检查（非放行）

这是继续迭代的 **当前数字停机夹具**。原432/476有交叉轴线，不能搭；424取消了该实物冲突但没下角挡。428更换两个独立的原厂薄轴孔梁41677、在原止肩轴上内移0.4mm，同时保留现有A2中央托柱和双横锁。无回位带，不用电，不撤柱、不翻方、不拧层、不宣称力确认。

- [轴线复验](five-x-heel-short-stop-axes.json)：四组短横87083与纵3705的最小名义X分离为 **1.2mm**。机械头外缘能在15100入口反向浮动，入口/止肩相同径；反移到−1.5mm时深入较小的孔喉，独立真实截面见证严格实体包含。有挡不表示游隙、插接力度或持续疲劳已经测量。薄梁与轴肩附近的切面可能相切，不能把1.2全算所有件间净空。
- [上下机械角挡](five-x-heel-short-stop-stops.json)：每0.1°，−23.9清/−24.0首严格（32316碰41677，例`[45.0043912,-40.0170818,6.1272604]`）；+3.8清/+3.9首严格（32316碰43857）。这些是铰鞋相对原壳硬限的样点，不是机芯能连续或带载用此角。
- **深限位不能当无带进方停靠。** [−23.9°示例](five-x-heel-short-stop-low-approach.json)里8只真实6536钥匙块进入理想方联合包络，其中一只入点 `[16.029718,-27.9246893,14.6321071]`。鞋即使未触下限，所连硬件也会碰方。[−2°对照](five-x-heel-short-stop-approach.json)只在新增件上检查、数学上无任何理想方包络严格穿入，并在16个双侧同步/非同步X点无新增对固定掌/对侧干涉。不据此宣称已有机构能自动停在−2°。
- [27个离散姿态](five-x-heel-short-stop-audit.json)：Y−0.25的中心柱帽、轴仍硬穿，禁止请求该姿态。正Y可以架空原台，接触/受力需量测。两边夹锁销的实物装配和运动未验证；只在既有机械台架基础上追加数字检查。

[单个LDraw姿态](five-x-heel-short-stop-inspection.mpd)为+0.5/+0.25/−0.5 mm取证画面：427个渲染根，分析时单个完整EV3模型拆成壳和轴所以428件。427不是四种方案、不是整机可解。

## 复算

用[短轴424的相同缓存构建和截面依赖](five-x-heel-short-notes.md)，保持历史432只用于负证。随后在仓库根运行：

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
T=$(mktemp -d)
node "$H/five-x-heel-unbanded.cjs" "$PWD" > "$T/rejected.json"
node "$H/five-x-heel-short-stop.cjs" "$PWD" > "$T/stop.json"
python -B "$H/five-x-heel-axis-check.py" "$T/rejected.json" "$T/stop.json" --output "$T/axes.json"
python -B "$H/five-x-heel-audit.py" "$T/stop.json" --output "$T/corners.json"
python -B "$H/five-x-heel-stops.py" "$T/stop.json" --limit 35 --output "$T/stops.json"
for A in -2 -23.9; do
  python -B "$H/five-x-heel-approach.py" "$T/stop.json" --angle="$A" --output "$T/park$A.json"
done
python -B "$H/five-x-heel-export.py" "$T/stop.json" "$T/corners.json" --output "$T/stop.mpd"
```
