# 单掌 V5：原厂水平容错与垂直预压试件

**不降柱、不上电、不翻方、不转层。** 继续用同一只掌和原厂 Technic。A2是装好的数字X-only候选；C是独立原厂弹簧试件，不在A2装配里；B是经复算被否决的零预载试件。未测实物受力，不能从数字装配放行整机。

## A2：改硬干涉而不是用夹力挤过

[383件原生MPD](five-x-tolerant-a.mpd) 含退开377件/闭合383件、244个原厂内嵌定义。沿用V4的双轴承、1:1同轴驱动、双横锁和固定四柱。不再让宽立梁及突出的半轴套伸进方的Z窗口：把轴套移出，原厂侧限换成短芯+薄桥+真实圆杆线限。X改11478薄轴孔挡、3L 4519及41677薄桥；不靠把过长轴硬顶转环。[A首版的轴端干涉](five-x-tolerant-a-rejected-overlong.json) 保留作反例。长托鞋32316各张开一整段实际承托平顶。用原厂目录零件，不表示11478/41677或弹簧已经在用户库存。

- **连续理想方包络：** [检查](five-x-tolerant-a-interval.json) 对X/Z偏移的整个±0.5mm、Y∈[0,+0.25]并集裁剪，闭合机器原生表面无严格侵入；相对中面所有滑动件最少留在自己半空间2mm，因此在纯X外退/接近过程对同一理想方包络仍不侵入。该结论只针对轴齐的理想方及纯X，不等于机器自互扫、工件真实形状或稳定承载。
- **离散装配复核：** 11档新增件相对静掌未见严格侵入；隔离空载73角档相对真正的固定筒未见新增跨体证据。108条仍留在实际轴孔/半轴套/原厂配合，不冒称实物插拔。两个姿态用原项目LDrawLoader脱网真实载入，531,214/533,262三角、零网络。54格明确使用未解输入，结果0转层、原状态不变。
- **正接触与缺失负例：** Y=0的九个X/Z组合每只托鞋平顶投影约31.98–34.19mm²，V4名义约4.17mm²。只有两侧实际同时承载时支撑多边形条件才成立，去任意一侧的几何重心投影为负例。Y=+0.25mm纯空气，不得说托到；Y=−0.25mm把已经上位的中柱（和刚性鞋）放进理想方体，是明确不可能的固定刚体摆位，不用软仿真覆盖。

## 独立Y顺应试件：先否决B，再保留C

| 原厂候选 | 可复验的几何事实 | 不能推出 |
| --- | --- | --- |
| B，45590双轴孔橡胶连件 | 真45590的两孔相距8mm；为接触Y=−.25/0/+.25mm，柔性轴孔需分别上移0.075/0.200/0.325mm；实际两硬挡居于检查接触角以外。 | 零预载的橡胶要回到低位，方向是下拉而非上托。不能把几何接触说成能承重，此版拒绝。 |
| C，89953软弹簧+32140原厂直角臂 | [独立原生MPD](five-x-tolerant-c.mpd) 从原生自由眼距44mm，到三个需求姿态的实孔距约40.038/40.100/40.163mm；名义预压分别3.962/3.900/3.837mm。伸张方向经直角臂使鞋向上；单位假想轴力1N对应约−8N·mm，仅证明方向。壳/轴/环是真件，两侧硬挡保持。 | 机身原生线圈没有变形解算；还不知道实际弹簧行程、力、摩擦、磨耗、左/右分载重复性。C自主试件**未接进A2**，更不能允许撤柱或翻方。 |

C若要验证，先空载按到真实下止挡、确认活塞不过底、鞋能无卡回位，再在保持四柱的台架上记录左鞋、右鞋和中柱的独立反力与锁轴双向位移。不能用外部手/秤替掌承方，不能靠中心柱降下才让鞋碰到方。预载太小不能分载；太大可能架空四柱、增加夹偏，不能凭调大电流补偿。

### 复验命令（同目录，/path/to/checkout指真实原生零件检出）

```sh
python -B five-x-tolerant-a-export.py /path/to/checkout
python -B five-x-tolerant-a-audit.py /path/to/checkout
python -B five-x-tolerant-a-motion.py /path/to/checkout
python -B five-x-tolerant-a-interval.py /path/to/checkout
python -B five-x-tolerant-a-load-geometry.py /path/to/checkout
node --max-old-space-size=4096 five-x-tolerant-a-check.cjs /path/to/checkout
python -B five-x-tolerant-b-audit.py /path/to/checkout
python -B five-x-tolerant-c-audit.py /path/to/checkout
python -B five-x-tolerant-c-export.py /path/to/checkout
node five-x-tolerant-c-check.cjs /path/to/checkout
```

两套原生定义：[LDraw 45590](https://library.ldraw.org/parts/9043)（`1cf34bb60011d7551a579a749e6bebabc4632a39eadc4aceae59f346a53d2904`）及[LDraw 89953](https://library.ldraw.org/parts/list?tableSearch=89953.dat)（`0096b9018805a26555380f1a3564a1b4c026262cc78f245826478ee6a3d4ba19`）。查看受力文件均为场景假设/几何，不是用户实测。V4原始数字链与停机门见 [V4文档](five-x-direct-v4-notes.md)。
