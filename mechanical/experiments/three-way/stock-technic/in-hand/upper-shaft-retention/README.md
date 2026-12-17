# 单掌上轴局部 39793 止退 work-in-progress

对已授权的 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f 做离线静态 CAD 复核。使用 OEM Technic，四柱固定原位，同一原掌，无外台接方、无控制更改、无实物和带载验证。没有层提交。

|门|结论|
|---|---|
|原上 4519|+8 mm 失去前孔名义搭接，原厂 24316 替换因硬肩命中原 32140 拒绝；+Z 空间探针不等于新锚。|
|不同真反力座|不同的原静32278有Y孔和Z孔，两工位 +Y/+Z 或正常服务路径分别测。原近脚不拆。39793 裸件从 +Z 附近到位并用真面挡住原轴：Z60 上名义接触0.87577051 mm²，+0.01 mm 虚拟退即穿入。[55.9847,−79.197,60.01]。|
|实际销的职责|两根OEM 6558分别从+Y、+Z装入，名义实体至少分离0.8796 mm。两个装序离散点只出现各自预期的原厂弹性扣唇/孔口交叠；不把刚体相交说成实际装得进。依次抽出任一向其外端 +24 mm 时另一销和挡块均仍在原位，没有另一个独立硬肩接管其外逃。内部相反方向碰另一销不解决这一故障。|
|工程状态|保持 HOLD。不能给出拧方、掉电或承载验收；原厂销的实际弹性扣持力和动态疲劳均未知。不能因这块挡件到位宣称 U 已持或单掌已经能换握。|

## 完整源回放

    sh replay-from-repo.sh /path/to/local/quadcuber

需要本地 Git 对象和 Node/Python/NumPy；既不 checkout 也不写 Git。清单中的文件从固定提交无修改地解到隔离临时目录；校验全部输入 SHA，先再生工作态，再字节比较留证。不依赖已附大 MPD 或 ignored viewer/meshes.js。

最初五个主要原厂网格源为 FB0-held.mpd（ab3e86fb…）及此前车架/升降建模的四个封闭附源：turntable-stock-integrated-study.mpd、five-x-direct-v4.mpd、five-x-heel-short-inspection.mpd、five-x-level-shoe-stock-band-x96-inspection.mpd。完整哈希与静架输入、输入生成器按源顺序扫描的其余基线原厂仓图、R8 24316（Owen Burgoyne，CC BY 4.0）均见 commit-inputs-sha256.txt，每个文件独立验证。所有新导出三角面来自这些明确原厂仓文件，不在 staging 内重复分发。五个每站216件 MPD 工位由五工位注册（只有坐标、LDraw件号、姿态）生成，历史 204 件基底经逐三角核对；重建的下架 SHA db04cb3231dcb973518e680ac2c977b1d1d04f1980a1229280705add250b1da9，B工位 SHA c3d1361da182a6b67051773318b797b2f9d5db5cd9a172f07cb2ae53fdaa2d48。若只复跑 retain 子目录还可显式提供这份本地 B 派生输入；合并入口自动生成。
