# 四臂 287 件局部复现：需要历史工作区（HOLD）

**仅克隆仓库不能复跑。** 本目录的 `manifest.json` 和 `replay.py` 是局部覆盖层和检查器，不是独立 CAD 交付。已验证的历史工作区可供项目继续验证；不需要用户寻找私有脚本，不把这份局部资料当作已经可拖动的新版整机。

## 当前可核内容

同一原生 283 件母件来自 247 件基线、去掉 8 件、加入 16 件止位件与 28 件支架件。每次只改一镜，结果为 287 件。状态是 `h=0` 下的四组 `(q,j)=(0,-1),(0,+1),(4.025,-1),(4.025,+1)`。覆盖内容：32525 U80 载体、反装 U48、U104/U112 各一只 6536 与 4519。四个状态的新件共 16 次逐件严格相交检查无新增；反装销与本侧三处预期配合仍有交线，不证明无损座合。完整 60485/末端挡、连续运动、双向止退、实物均未验。

已有历史工作区时可运行：

```sh
python -B replay.py --historical-generator /absolute/path/to/verify_shear.py \
  --base /absolute/path/to/base --archives /absolute/path/to/archives
```

依赖 Python 3 和 NumPy。检查器验证指定历史生成器 SHA-256。所需但未核实有可独立获取的 Git 路径：历史 V104 `verify_shear.py`（见 manifest 哈希）、`relocated.py`、父级 H 止挡 `audit.py` 及其同级几何/保持模块，和由这些源码核查的原件输入清单。历史祖先源码 [d63a4b0 / 11478-main-V-carrier](https://github.com/gonewx/quadcuber/tree/d63a4b0974a66eeeb21a367c4cd9314561ed3d55/mechanical/experiments/three-way/stock-technic/four-arm/11478-main-V-carrier) 及 [c5835d5 / 原 55013 档案](https://github.com/gonewx/quadcuber/blob/c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f/mechanical/experiments/three-way/stock-technic/four-arm/axial/ldraw/55013.zip) 可查，但不能替代上述 V104 生成器。可选 `--long-axle` 使用官方 60485 的 2025-09 顶层定义与历史原件依赖，不声称依赖字节与最新官方库一致，也没有新版完整装位的运行结果。

## 独立交付尚缺什么

环境恢复后须从已核的母场导出四个状态，分别保留 283 件母场与对应 287 件局部场；不要手填缺失零件。每行 JSON 应具备稳定的 `instance_id`、官方 `part_id`、`origin_mm`、方向矩阵（行列约定明示）、`group`、侧别、q/h、保留/替换来源和专门的配合白名单。记录官方件目录版本、依赖校验和、遇缺即报错，并随每个状态保存坐标清单哈希、件数、真网格检查见证，禁止把原件或预期配合悄悄过滤。

可用 LDraw 原厂引用的 MPD 表达上述静态状态：每个 `0 FILE` 区块给一个独立场景；每条类型 1 记录只有颜色、按 mm / 0.4 换算后的平移、3×3 变换和原厂零件文件名；实例 ID 与配合规则放在配套 JSON。**这种 MPD 无需原厂网格即可读取引用和坐标，但渲染、碰撞或手势验收必须另装匹配的原厂 LDraw 库。** 不嵌零件或子件几何、不分发第三方网格。当前尚未导出或验收这些场景，不能把这一说明算成可打开的 3D。
