# G24-RK 新原厂架：独立前后止挡版

**裸架、断电手动的数字架构验证。** RK 独立于原R2和129/R6。没有夹头、装方、力学验收和自动化；不授予上电。R2 有两个端销零余量的真实反例，不应按原R2位姿把载荷当只走硬梁。

- **后座**：将原中央32316和外两件32524替成一根贯通原厂15L 32278，在原U0/V0一体注册 W24长导、W32结构连轴、W40旧立柱连接。原U−4中心工作面、U12独立行程挡保留；删除两个真会顶3749的6558/中隔。旧W16改为只有真实圆孔，孔口与3749后卡唇有0.588 mm局部径向CAD余量。达到原止位没有共面材料，独立+0.8 mm扰动也未见该孔口硬穿，不称附加可走行程。
- **前挡**：U36原梁止面保留。原厂99008中间8mm圆段在U44..52真实40490圆孔内，前后分别被60483/6536真十字孔肩面卡住，每侧各有约4.704 mm²名义面；不把半套离合当双向正锁。真正W16圆孔空出，旧动销不再顶新销。同处+0.8mm局部探针未见硬交叉，不作许可。初试从W32搭同标高横向前支架撞真15100/原横2780，弃用。而RK的前6536正交W孔在V−8，通过原32316的空孔和同一规格现有上销锚定，下锚不移。
- **操作证据**：原16mm行程、同一4F基础、48.8台面。手闩32054仍须由独立支承并无载拔插；程序中只是几何状态，不能命令实物。原厂P1双键端口及B5持相邻层证据各自独立，没有登记为RK已接方和旋转负载。

## 文件

- `s1-g24-rk-bare-two-poses.mpd`：四台伸位1037件、R退零两闩离架1035件。原厂 Type‑1 真实零件和依赖；导出三角逐件与代码审计匹配。
- `s1-g24-rk-bom.csv`：两个状态的官方件号/色计数。
- `s1-g24-rk-motion.json`：各正负90°/180°的离散手动锁、裸转、拔销、退位、空回归零、进位及逆序复闩。其余三邻用同RK架，载台与足件在场。不是连续碰撞、公差、实测重复性或自动驱动。
- `s1-g24-r2-front-independent-stop.json`、`s1-g24-r2-rear-independent-bridge.json`：前后隔离工程见证。旧R2的同时销端反例、诊断B5空回硬撞见 `S1-G24-PORT-AND-STOPS.md`。

## 复算

同一 dd9887f 的底盘工作树和 cdd8e07 公开裸架MPD，Python/NumPy/SciPy/VTK，原厂依赖随各文件资产加载器，保持新的路径独立。

```sh
PYTHONDONTWRITEBYTECODE=1 python s1_g24_r2_frontsplit.py --base /path/to/dd9887f
PYTHONDONTWRITEBYTECODE=1 python s1_g24_r2_rearbridge.py --base /path/to/dd9887f
PYTHONDONTWRITEBYTECODE=1 python s1_g24_rk_model.py --base /path/to/dd9887f --arms RLFB
PYTHONDONTWRITEBYTECODE=1 python s1_g24_rk_export.py --base /path/to/dd9887f
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_s1_g24_r2_port_and_rk.py test_s1_g24_rk.py
```
