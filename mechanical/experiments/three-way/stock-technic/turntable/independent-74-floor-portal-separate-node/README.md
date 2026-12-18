# 74底横外三角：Z48独立节点，数字装入通路有进展，受力HOLD

保留原74件、左圆承和原11478下托，不改旧档。不接止面、马达或控制。不等于整机验证、实物装入批准，或带方快拆。此前Z32的两销8 mm共占留在独立负对照，不复用同孔。

- **原厂改位：** 保14件版的10件位置原样。三角下脚改用40490外延的真Z48孔（与最近原机Z32根销相隔16 mm），18654真实间隙件和原6558独立接合；32524斜梁改连Z72后柱的新真实Y−104/X通孔。三角仍是24/32/40 mm，投影面积384 mm²，17组真圆孔轴射线有空芯和实体孔壁。原X向Z24/Z32两底销不变。新旧不同轴，静态没有一对无关严交。
- **装拆几何：** 不带两底根销的原厂架从−X整组32 mm装退，各161样清；连续AABB只剩原底横与40490外延终点0 mm共面。两底销外侧各81样，斜撑两销外侧各121样，正、反均无无关零件碰撞。只记录指定原厂圆销/圆眼功能副的网格严交，并不模拟弹销压入、保持或插拔力。不能把这些样点写成已实装。
- **保原动作：** 原下托0..4 mm 81样无异件交；逐对使用名义真实半径/Y带，考虑保留原74、左圆承、旧下托全4 mm，任意偏航新静架与上述随转件的连续分离下界仍5.75076292 mm。不是方体误差或动态间隙的包证。
- **回力仍未过：** 真上孔(-64,−24,56)施归一化+Z单位力，以两旧销中心(-44,−136,28)为切面，Mx=112、My=20 N·mm/N；两点相隔8 mm的一个理想静力分配为Z24 (Fx,Fy,Fz)=(+2.5,−14,−0.5) N/N、Z32 (−2.5,+14,−0.5) N/N。换向会交换需轴向张拉的根。旧件X共面向外可分离，不能靠两平面支持自平衡张力偶；2780是否形成可靠双向实肩、何时传力及多少载荷均未证。少一根的单点理想模型不能同时承同一路反扭（本身不是实物掉落证据）。斜撑自身上节点+Z的理想轴力倍率1.66667仅该节点，不可当顶端完整反扭或额定值。

## 本地复核
QC_FROZEN为实际Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34；w为已有工件共有目录。10个路径均已存在，无新资产或对旧档写入。

```sh
sh "$w/qc-independent-74-floor-portal-separate-node/verify.sh" \
 "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
 "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
 "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
 "$w/qc-independent-57-four-way-D-guide/witness.json" \
 "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
 "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
 "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
 "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
 "$w/qc-independent-74-left-round-bearing/witness.json" \
 "$w/qc-independent-74-floor-portal-triangle/witness.json"
```
