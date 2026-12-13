# 五项受限接触任务

**研究版，主榜尚未准入。** 五套场景都能用仓库的 FR3 手指碰撞几何排除直接接触，并有参考工具在独立刚体测试中完成指定操作。尚未获得 Isaac Sim 中 FR3 自主抓取工具、搬运及完成操作的端到端成绩。

## 任务和验收

H1 在仪器附件区装片。H2–H5 是放在对应仪器旁的独立训练夹具。它们模拟装样、校准或维护环节，无法直接驱动上游仪器或产生真实实验数据。原理来源见下表，所有护套、接口、行程、容差和工具尺寸均为自建。表中入口是净短边，深度是从入口到最近目标碰撞体的距离，单位为 mm。

| 编号与依据 | 入口 / 深度 | 做什么才成功 | 参考工具与应排查的捷径 |
|---|---:|---|---|
| H1 FTIR · [透射样片](hard.md) | 10 / 69.9 | 青片 B 装入空光路，样片有支撑且位置误差 ≤0.75 mm、角误差 ≤1.5°。22 × 8 mm 光束通过 B 窗口前后两面，全程不碰膜 | 薄片钩托起上横梁。先试普通弯钩能否装片 |
| H2 UV–Vis · [双叶狭缝](https://www.thorlabs.com/catalogpages/Obsolete/2022/VA100C.pdf#page=2) | 3.2 / 24 | 左叶片固定，只调右侧拨块，缝宽 2.00 mm，中心偏置 +1.00 mm，两者误差均 ≤0.15 mm。不能触碰光学叶片 | 薄推片。优先排查细杆推动 |
| H3 荧光光谱 · [偏振附件](https://jascoinc.com/wp-content/uploads/2019/07/FP8000-Spectrofluorometer-Brochure-7.1.19.pdf#page=16) | 13 / 70.5 | 在 0–90° 内转动检偏器，理想正交参考系下的透过比例 cos²θ 落入 0.25 ± 0.015。禁止接触光学面 | 双齿拨叉传递扭矩。对照单杆沿圆弧推动一根柱 |
| H4 显微镜 · [照明对中](https://www.microscopyu.com/pdfs/Davidson_and_Abramowitz_2002.pdf#page=9) | 14 / 69 | 调节 XY 滑台，让 3.6 mm 方形标定视场四角全部落入 4 mm 方孔，固定基准不动 | 方头芯杆推动内缘。对照圆杆逐轴拨动 |
| H5 电化学 · [可换圆盘工具](https://pineresearch.com/products/disk-ejection-and-polishing-tools/) | 6 / 69 | 水平推送空白圆片至接收座，要求实际就座且面差 ≤0.15 mm。所有施力点半径必须在 1.7–2.5 mm，不能压中心 | 四点端头避开中心。对照偏置细杆或空心套筒 |

五项都要求接触证据、撤离、最后连续稳定 2 秒。拿到样片、拨动后缝宽不对、转过指定角度后又回弹、工具一直顶住圆片，均不能单独计分。H2–H4 的判据是简化光学或几何量。H5 的接收座和轴向导轨简化了真实装配。

## 为什么这副手指碰不到

[check_hard.py](../check_hard.py) 从两根手指各自的四个碰撞盒读取实际变换。每根手指的碰撞体连通，最远两点距离约 62.685 mm，内部至少容纳一个直径 15.2 mm 的球。这里允许任意旋转、斜插、单指推和指尖接触。

- H1、H3、H4、H5 的目标深度超过整指直径。若碰到初始目标，整根指头均在入口平面下方。由于底部和四壁封闭且指体连通，它只能全部容纳在腔内。腔体短边小于 15.2 mm，无法容纳上述球。H1 透明光窗也有实体碰撞。
- H2 的目标深度 24 mm 超过任意单个碰撞盒的半对角线 16.651 mm。接触时该盒中心必在入口以下，内切球直径至少 3.8 mm，而短边只有 3.2 mm。即便只用一个角也无法触及。
- 每项都对开放场景和拆掉一面挡壁的版本运行反例检查，两者均不能给出上述结论。开放场景是否可解仍需实测。

结论限于当前初态、刚性无穿透、固定座、仅原装手指直接接触且没有其他可借用物品。序列化缝隙按 0.0001 mm 容差处理。更换指尖、使用其他连杆、移动底座、振动或利用仿真穿透均超出证明范围。所有任务共用“入口受限”这一难度来源。不能据此推断其他夹爪或对应商用仪器的难度，也不能据此宣称必须设计新工具。

## 查看与复核

在已设置 LABTOOL_PYTHON 的 Isaac Sim 工作站，先运行第一条，关闭窗口后运行第二条。可将 H3 替换成任一编号。

```bash
python3 -m labtool guide --task H3
python3 -m labtool guide --task H3-open
```

灰白指针在临时会话层带动零件，FR3 保持静止。默认固定镜头显示完整仪器和操作点，隐藏静止机械臂及夹具近侧壁，碰撞仍在。FR3 按钮可切换工作台全景。H2–H5 的英文面板显示示意值。指针不会产生比赛记录。根目录 H*.usda 为无工具场景，probes/H*.usda 另加可自由拿取的工具和支架，直接打开前先解包。开放对照 H1 降低上沿，H2–H5 去掉护套。工具参考层和参考动作均应对被测设计器隐藏。

在普通 Python 环境中复核。可选的 MuJoCo 测试使用独立环境，避免修改 Isaac 的依赖。

```bash
python3 -m venv /tmp/labtool-probe
source /tmp/labtool-probe/bin/activate
python -m pip install -r requirements-probe.txt
python unpack.py
python check_hard.py
python check_exchange.py
python test_hard.py
python check_reach.py
python contact_probe.py
```

- [check_reach.py](../check_reach.py) 检查工作台取工具、抬起和工作轨迹共 975 个采样位姿。逐点检查关节限位、USD 正运动学回算和手掌与仪器包围盒间隙。未检查完整搬运路径、全臂碰撞或抓持力。
- [contact_probe.py](../contact_probe.py) 提取 USD 中的夹具和工具碰撞体，在 MuJoCo 中重建局部关节、阻尼和重力。规定工具位姿和速度，目标仅靠接触运动。每项只运行一个标称初态，检查接触表面、终态和最后两秒漂移。没有机器人、抓取过程或实际仪器读数。该脚本也不验证 H5 评测所需的独立就座信号。重建动力学与 PhysX 不等价。
- 本次 CPU 复核中，H1 单片就座并通过光路检查，H2 缝宽 2.0082 mm、中心 +1.0041 mm，H3 角度 60.1053°，H4 两轴剩余偏差 +0.1366 和 −0.0372 mm，H5 面差约 0.0082 mm。五次的最大接触穿透约 0.0104 mm。它们是开发检查值，不能用作策略成功率。
- 生成场景时先执行 `python build_hard.py`，再执行 `python build_probes.py`。修改几何、目标或手指后应重做几何及接触检查。

## 物理证据和准入

`python score.py trial.json` 读取 task、hz、mode 和 frames。H1 只记录 B，H2 的 q 只含右叶片位移，旧版双片和双拨块记录不可混用。H1 见[装片协议](hard.md)。H2–H5 见[判定代码](../labtool/hard.py)和[单元测试](../test_hard.py)。每帧包含连续 step、source=physics、invalid、base_fixed、withdrawn、protected_contact，以及 q、hand、tool。q 是 PARTS 顺序的关节位移数组，单位 mm，H3 用度。hand 和 tool 分别记录直接接触的刚体下标。H5 另需 receiver_engaged 和施力时的 contact_radii_mm。工具组需 bilateral 和 lift_mm，先双侧抓紧并抬高至少 20 mm 达 0.2 秒，随后允许降低至操作高度，脱手则重新验抓。design 另需 new_valid_design。裁判必须独立记录这些量，缺失证据不能用动画补全。

使用 `python check_trials.py 受限组记录目录 H3` 单独审计每项。每个种子配对 bare、rod、hook、fork、socket 和 expert 六个基线。30 组不同初态，每组 120 Hz，最长 60 秒。先用开放对照检查裸爪策略能力。受限组任何有效裸爪或固定工具成功例都否决该项进入自主造工具主榜，人工专用工具至少成功 24/30 才可进入复核。裸爪无法完成但普通工具可解的任务只适合工具使用对照。尚需 Isaac 整机控制器、可信的接触记录器、配对实测及对真实夹具的尺寸复核。
