# 整机演示与裸爪反例筛查

保留 I1、I3、I4、I5 的原编号。I2 比色皿顶部外露，原装夹爪存在直接夹取的候选路径，已从播放和任务清单删除。I6–I11 是新增的六类。每台只显示一个动作。所有演示均在静止、无样品的模型中进行。I 系列没有用于排名的物理成绩。

## 判断依据

先固定 FR3、原装手指、仪器和夹具，再让裸爪使用任意可行姿态。允许非破坏性的单指推、拨、沿边换抓和利用已有接触面。只有与实际操作相符的限制才可计入任务，例如参比盘必须留在原位。不能为提高难度而临时禁止一条有效路径。取出任务还需确认目标受控并完全离开原槽，装入任务还需确认松手后由正确部件支撑且位置稳定。以下终点均为演示的几何检查，最终接触和稳定性须由独立记录器验证。

| 编号 | 需要保持的操作结果 | 裸爪可能遇到的限制 | 首先尝试推翻的办法 |
|---|---|---|---|
| I1 红外光谱仪 | 薄片落到卡座底面，光束四角穿过窗口 | 入口 10 mm，夹指难以随片下降 | 放到导轨后松手，靠重力入座，再用单指压紧 |
| I3 干式恒温器 | 单块离座，相邻模块保持原位 | 模块约 80.1 × 104.6 mm，相邻间隔约 2 mm。0.1 mm 余量不足以单独支撑结论 | 尝试利用孔洞、边角或倾斜后换抓 |
| I4 显微镜 | 载玻片处于载物台中心，弹簧夹回到片缘 | 物镜下空间小，真实弹簧可能要求持续撑开 | 先检查能否从端部推入并利用片边拨开弹簧。演示会自动打开夹子，不能当作验证 |
| I5 酶标仪 | 孔板中心和伸出板托中心重合 | 85.48 mm 短边大于手爪行程 | 尝试夹边、夹孔和沿托架导入。原托架的碰撞代理需要细化 |
| I6 磁力搅拌器 | 搅拌子完全通过瓶口，瓶留在原台面 | 固定瓶姿下，14 mm 瓶颈无法容纳整根原装手指 | 先核对瓶能否移动或倾倒。若允许倒出，不适用固定瓶证明。另试现成磁棒 |
| I7 粉末 XRD | 薄衬片离开原样品座，座与挡边不动 | 衬片上表面低于边框 0.5 mm，前、后和横向余隙分别约 0.5、1、1 mm | 尝试压一侧翘边、侧向摩擦拨动。精确高度须另量实物 |
| I8 荧光光谱仪 | 滤片离开机内发射光路和舱口，旁边的样品架不动 | 滤片厚 2 mm，导槽宽 3 mm，顶边低于两侧导轨 6 mm | 导轨仅约束两侧，中央面仍可能被夹取。须测试正面与斜向捏取 |
| I9 管式炉 | 空瓷舟从炉管中央整个退出近端，炉管留位 | 任一端到瓷舟最近距离 234 mm，管径 14 mm | 排查管体可否移动及其他开口。普通拉钩能完成时仅作工具使用对照 |
| I10 旋涂仪 | 晶圆中心和吸盘中心重合，背面落到密封圈 | 直径 100 mm、厚 0.5 mm，无法跨直径夹持 | 测试短弦、边缘夹持及松手后的滑移。真空夹笔或通用晶圆镊可解时无需新工具 |
| I11 差示扫描量热仪 | 样品盘完全取出，参比盘仍在另一传感器上 | 25 mm 内腔难以容纳两片指垫和 6.5 mm 盘。两盘边缘间距 4.5 mm | 尝试斜入、错层接触和微推后再夹。细镊子是重要对照 |

## 哪些结论有几何依据

[check_access.py](../check_access.py) 检查当前模型的实际碰撞网格。原装单指的四个盒子相连，最大两点间距约 62.685 mm，内部至少有一个直径 15.2 mm 的球。I6 瓶颈中连续 86 mm 和 I9 炉管连续 516 mm 的截面外接直径只有 14 mm。假设壁面固定、无穿透、手指从管外出发，若指尖能越过这段直通道，首次到达远端时整个连通手指都必须位于通道内，和内含球的尺寸矛盾。I9 两端均须考虑，瓷舟距任一端均大于指体最大跨度。脚本还核对目标通过孔道的几何余隙。I9 的最小保守余隙仅约 0.021 mm，当前模型不适合据此推断实际拖动成功率。

这只排除了上述两种初态中的直接伸指接触。I7、I8、I10、I11 分别检查局部边框、导槽、跨径和正向夹持限制。I11 的 36.9 mm 来自两个 15.2 mm 指垫及 6.5 mm 目标，假定指垫与目标正对且同层。不能外推到任意策略。

## 文献与操作来源

下表列出设备在论文中的使用实例以及机械操作的参考。它们不证明任何品牌的商品尺寸、夹爪难度、特定工具的必要性或期刊使用频率。新增模型的尺寸、朝向与行程均是仿真设计。

| 设备 | 论文中的实例 | 操作依据和模型差异 |
|---|---|---|
| 磁力搅拌器 | [Nature Communications · 磁力搅拌](https://www.nature.com/articles/s41467-021-20989-9) | [Corning 搅拌子取出棒](https://www.fishersci.com/shop/products/corning-digital-hotplate-stirrer-stir-bar-retriever/1497250)。沿用台面，在其上增加模拟的窄颈空瓶和搅拌子。无磁力仿真 |
| 粉末 XRD | [Nature Communications · Rigaku MiniFlex](https://www.nature.com/articles/s41467-024-51710-1) | [Rigaku 样品座选件](https://resources.rigaku.com/hubfs/2024%20Rigaku%20Global%20Site/Resource%20Hub/Knowledge%20Library/Brochures/MiniFlex_Brochure_ja_CJD787L_Single_Low.pdf#page=5)。使用原机座和原门，薄衬片为自建件，仅占转轴前方的可用区域 |
| 荧光光谱仪 | [Nature Communications · JASCO FP-8350](https://www.nature.com/articles/s41467-026-70456-6) | [JASCO FP 系列滤片座说明](https://jascoinc.com/docs/legacy-product-pdf/fp6000-specs.pdf#page=16) 介绍同系列早期产品的舱内附件。按现有 FP-8350 网格的发射窗口和舱底自建滤片座，未宣称原厂装配一致 |
| 管式炉 | [Nature Communications · 管式炉及氧化铝舟](https://www.nature.com/articles/s41467-026-73107-y) | [实验室炉管与推杆操作实例](https://www.gtuttle.net/fabrication/lab/sops.pdf#page=25)。自建开合式冷炉、透明管和空舟，仅展示取舟 |
| 旋涂仪 | [Nature Communications · 晶圆旋涂](https://www.nature.com/articles/s41467-020-16200-0) | [佛罗里达大学 Laurell 旋涂仪 SOP](https://nrf.aux.eng.ufl.edu/_files/documents/156.pdf?v=2#page=5) 描述晶圆对中工具和吸盘。自建通用模型，不执行旋转或抽真空 |
| 差示扫描量热仪 | [Nature Communications · DSC 及铝盘](https://www.nature.com/articles/s41467-026-68505-1) | [TA Instruments 测量池结构](https://www.tainstruments.com/pdf/literature/DSC_2910.pdf#page=2) 和[样品盘、参比盘的区分](https://www.tainstruments.com/pdf/literature/hotlinespring02.pdf#page=2)。自建双位冷态结构，未模拟热信号 |

## 复核

在仓库根目录的普通 Python 环境安装 requirements.txt 后运行以下命令。USD 已随仓库提供。只有维护者修改几何后才需运行生成器。

```bash
python3 unpack.py
python3 test_instruments.py
python3 check_access.py
```

[build_instruments.py](../build_instruments.py) 生成 guide_assets 下六个独立 USD 图层。I6–I8 引用原设备。I9–I11 共享 workcell.usda 的 FR3、桌面与灯光。机械部件通过临时会话层移动，未建立完整的刚体接触、力控、支撑和抓持记录。真实评分前应先跑裸爪、固定工具和人工专用工具的配对试验，并按[准入协议](benchmark.md)处理反例。
