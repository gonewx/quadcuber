# 单掌候选：水平托面，独立36件研究件

**与430浅停是不同试件，未装到整机。** 430原鞋为了向上0.25mm绕轴斜1.249°，名义平面重叠从31.982–34.191mm²变成0，中央台也可能落空0.25mm。这里用平行四连杆，让两只原厂32316鞋随平台上下、始终水平。力、摩擦、长期磨耗、自复位、停位与接口仍未知。

- 两根原厂32523提供16mm真孔距，竖向上下铰轴8mm；为了不出现几何转动导致的并障，**上/下杆用不同X平面**。两端用实际原厂销，较长一侧使用6558和3713真实套叠，数字核对具名销与圆孔。重叠只认作装配接口待实物验，不推夹紧力。
- 当鞋平台走+0.25mm，真连杆角约+0.895283°，沿Z的几何侧移0.001953mm，平台不绕轴偏。九个X/Z角点、每个高度±0.25/0，共27站位，[ native CAD报告](five-x-level-shoe-audit.json)各高度有38条具名零件配合和0未发现以外的严格相交，2鞋每个平面面积均在31.982–34.191mm²间。合页扫掠只是样点，不能读作全机受力验收。
- [早版反例](five-x-level-shoe-rejected-stacked-rods.json)暴露了原来两根相贴连杆在倾斜时互相切入、固定杆挡住一侧销；这是不能把层次动画当结构证据的地方。
- **负Y只用于试件行程。** 不能让方体落到真实台帽下。旧[中央柱八件硬证](five-x-stand-belt-witness.json)不变；不撤柱、不上电、不翻方、不转层。小样没有中央承重或真实自找平力，只证明改变约束方式能在数字刚体模型里保留平顶。不能据此下单或给力阈值。
- [单帧原厂MPD](five-x-level-shoe-inspection.mpd)是+0.25mm，只含36个小样真件，不附造出的魔方或托柱，不是运行影片。

### 复算

使用同一独立检出与[V5/430的缓存预备步骤](five-x-heel-unbanded-notes.md#从独立检出复算)：

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
T=$(mktemp -d)
for Y in -0.25 0 0.25; do mkdir -p "$T"; node "$H/five-x-level-shoe.cjs" "$PWD" "$Y" > "$T/$Y.json"; done
python -B "$H/five-x-level-shoe-audit.py" "$T/0.json" "$T/0.25.json" "$T/-0.25.json" --output "$T/audit.json"
python -B "$H/five-x-level-shoe-export.py" "$T/0.25.json" --output "$T/example.mpd"
```

进整机前，先把固定背梁连到**原X杯壳的两个有名原厂孔**，再用实际移动装配和托柱扫过X进退。外部台架只准测力，不作为机器人抓方期间的支撑。必要的弹性预压力、重复性与动态失持仍需独立实测。
