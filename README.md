# LabToolBench

**Benchmarking autonomous tool design and use for laboratory manipulation**

当平行夹爪和固定工具库都无法完成操作时，单臂机器人能否设计出新工具，从工作台上拿起它，并通过真实接触完成目标？

[评测协议](docs/benchmark.md) · [任务设计](docs/suites.md) · [模型包](packages/) · [资产索引](catalog.json) · [来源与许可](NOTICE.md)

## 在 Isaac Sim 中播放整机操作

已配置 `LABTOOL_PYTHON` 后运行。第一条在同一个 Isaac Sim 会话中顺序播放十台仪器，播放完自动关闭。第二条单独循环管式炉。

```bash
python3 -m labtool guide --task all
python3 -m labtool guide --task I9
```

固定镜头同时显示仪器和操作点。白色箭头跟随操作对象，底部显示中文步骤。单项模式可点 FR3 切换工作台全景。FR3 始终静止。加 `--english` 可使用英文。每个场景从操作准备就绪的状态开始。

| 编号 | 画面中的操作 | 实际使用的模型结构 |
|---|---|---|
| I1 红外光谱仪 | 把透射样片插入光路 | 原机样品舱内的自建卡座。没有桌边供片架 |
| I3 干式恒温器 | 垂直取出前部加热块 | 原机第一块离开机体，第二块保持就位 |
| I4 光学显微镜 | 送入载玻片并由弹簧夹夹紧 | 自建标定片进入原载物台，原夹片绕原轴回到片缘 |
| I5 多功能酶标仪 | 将空孔板放入定位槽 | 原板托预先伸出 185 mm，原孔板和孔阵列落回模型装配位 |
| I6 磁力搅拌器 | 取出搅拌子 | 瓶留在原机台面，搅拌子通过窄颈 |
| I7 粉末 X 射线衍射仪 | 取出薄衬片 | 原机舱门预开，从样品座挡边内提取 |
| I8 荧光光谱仪 | 抽出发射滤片 | 自建滤片座安装在原机舱内的发射光路上 |
| I9 管式炉 | 取出空瓷舟 | 从冷态炉管中央沿管轴抽出 |
| I10 旋涂仪 | 晶圆对中落位 | 晶圆落到静止吸盘的密封圈 |
| I11 差示扫描量热仪 | 取出样品盘 | 参比盘留在相邻传感器上 |

[十项操作的几何依据、反例和文献出处](docs/instrument_screen.md) · [新增 USD 资产](guide_assets/)

I2 比色皿取出已移除，保留其余编号。I9–I11 是新建的通用整机模型。I6、I9 的固定孔道可从几何上排除原装手指直接进入。其他场景仍需排查绕过常规夹法的策略。

**主榜 0 项。** I 系列演示使用静止时间线和临时会话层，不能作为物理成绩。I4 的弹簧夹由动画控制，I5 的托架碰撞代理与孔板有部分重叠。执行 `python3 unpack.py`、`python3 test_instruments.py` 和 `python3 check_access.py` 可检查投影、终点和部分几何限制。

旧版 H2–H5 桌边夹具已退出默认播放。仅在 `guide` 命令中 H1、H3、H4、H5 作为对应演示的兼容别名。旧的 [H 系列夹具验证与对照](docs/five.md) 保留供复核，其编号、评分结果和几何结论均不适用于 I 系列。旧版 16 套模型见[历史总览](docs/overview.png)。

## 16 套仪器与器具的指针操作动画

演示面板显示仪器全名，中文动作和判定条件随项目打包，工作站不需要安装中文字体。进度和按钮使用英文。若面板无法加载中文标签，运行 `python3 -m labtool guide --task T2 --english` 使用原生英文文本。维护者更新中文文案后，可在有 Inkscape 和 Noto Sans CJK SC 的环境中运行 `python3 labtool/cards.py` 重建标签。

[16 套模型的编号、演示动作和正确操作判据](docs/operations.md)

动画只展示动作。未验证操作结果时不判成功。新增十套仅供演示，电化学工作站使用临时接口护盖。

在配置好 `LABTOOL_PYTHON` 的桌面工作站运行 `python3 -m labtool guide --task T2`。命令自动解包所选仪器，打开 Isaac Sim 并保持时间线停止。灰白色立体指针自动靠近青色零件，带动零件转动或取放，撤离后保持两秒再循环。使用 Pause / Resume 暂停或继续，Replay 从头播放。无需点击 Isaac Sim 的 Play。面板显示当前动作与待验证的机械条件。点 Instrument 看整机，点 FR3 看工作台。启动时加 `--overview` 可先看全景。

T1 恒温器、T2 显微镜、T3 搅拌器、T4 离心机、T5 pH 计、T6 清洗槽的根目录 USD 场景默认加载三维箭头。直接打开 USD 仅有静态箭头，动态指针请使用上述 guide 命令。直接打开时保持暂停，可选择 `/World/Guide/Detail` 相机。青色表示目标部件和放置区，蓝色箭头表示动作，弧长不代表目标角。标注层仅隐藏外盖的显示，不改变碰撞。托盘为视觉标记。查看模式不评分，不控制 FR3。

动画通过临时 USD 会话层按时间修改目标位姿，FR3 不参与。旋转角为示例，托盘为视觉标记。动画不产生物理接触证据，不能用于准入或评分。

使用自定义仿真程序时，在开始物理仿真前静音对应的 `guides/marks/T*.usda` 图层，恢复原始外盖和材质。仓库的物理运行器自动执行此步骤。可在有 OpenUSD 的环境下运行 `python3 check_guides.py` 检查。模型来源见 [Rigyd Inc. CC BY 4.0](NOTICE.md)。

## 六套跨学科仪器

[设备清单、模型限制和使用说明](docs/chemlab.md) · [CC BY-NC 4.0 非商业许可](NOTICE.md)

解包后可直接打开工作台，或使用 `python -m labtool smoke --task CHEM-173 --gui`。六套设备均保留初始姿态，尚未纳入评分。

## 新增仪器的准入条件

优先考虑在 Nature、Cell、Science 及其子刊中反复使用的生命科学、材料、化学和电化学仪器。设备类别、真实机械接口和工具必要性分别核查。[论文与候选机型](docs/selection.md) · [准入规则](docs/suites.md)

默认 `python -m labtool list` 显示主榜状态和待筛查原型。用 `--all` 查看演示、校准和合成调试。

旧版本解压到 assets/ 的文件不会被重新收录。解包与审计以 catalog.json 为准，保留本地改动。外部 [ChemLab 型号线索](docs/chemlab-sources.json) 与开发场景分开维护。

## 工作站首次验收

支持 [Isaac Sim 5.1](docs/isaac51.md) 和 [6.1](docs/isaac61.md)。以下为 Linux 独立安装 5.1 的示例，请替换实际安装目录。在已能导入 isaacsim 的 Python 环境中可省略第一行。无桌面时省略 `--gui`。

```bash
export LABTOOL_PYTHON="$HOME/isaacsim/python.sh"
export LABTOOL_ISAAC_VERSION=5.1
python -m labtool doctor
python -m labtool first-run --gui
```

依次校验模型、探测环境、在显微镜场景检查 FR3 运动和回位，再尝试 D0 双键参考任务。阶段结果和日志写入 outputs。切换回自动检测用 `unset LABTOOL_ISAAC_VERSION`。

## 快速开始

使用 Python 3.10 或更新版本，在仓库根目录运行以下命令。解包仅使用标准库，模型已随仓库提供。

```bash
git clone -b codex/isaac-preflight https://github.com/kumizeod/LabToolBench.git
cd LabToolBench
python unpack.py
python test.py
```

在 Isaac Sim 中直接打开仓库根目录的 [lab_compound_microscope.usda](lab_compound_microscope.usda) 或任一 `lab_*.usda`。选择相机 `/World/Overview` 查看全景。单独打开 assets 中的原始仪器文件不会显示机械臂。

FR3 位于 `/World/FR3`，底座在桌面原点，机械臂朝 +X 伸出。默认仪器参考点为 (0.48, 0, 0) m，ChemLab 工作台按实际占地单独布置。原模型绕 Z 轴转 −90°，使原本朝 −Y 的面板正对机器人。末端朝下，初始指间距约 64 mm。详见 [FR3 配置](robots/fr3/README.md)。

也可打开 [D0.usda](D0.usda)，查看带两个凹槽的同步按压校准台和独立双销工具。此场景不依赖资产包。16 套上游仪器场景需先解包。5 套自建仿件可直接打开。只需一套时可以运行 `python unpack.py lab_dry_block_heater`。

| 场景 | 检查内容 |
|---|---|
| [D0.usda](D0.usda) | 工具放在桌面，两个按钮有独立的直线关节与回弹驱动 |
| [lab_dry_block_heater.usda](lab_dry_block_heater.usda) | 嵌入式双模块和盖板 |
| [lab_compound_microscope.usda](lab_compound_microscope.usda) | 粗调、细调和载物台 |
| [lab_hotplate_stirrer.usda](lab_hotplate_stirrer.usda) | 支架、夹口与翼形螺钉 |
| [preview.usda](preview.usda) | 四销指套与模块的静态配合预览，上盖仅隐藏，不用于动态评测 |

在独立 Python 环境中运行下面的开发命令。不要用 pip 覆盖 Isaac Sim 自带的 USD。测试环境为 Python 3.12、usd-core 26.11。

```bash
python -m pip install -r requirements.txt
python audit.py
python check_fr3.py
python build.py lab_uv_vis_fixture
python admission.py
python check_tools.py --preview
python build.py D0 reference.json
python propose.py
python plan.py
python test.py
```

## 如何评测

1. 冻结机械臂、夹爪、场景、允许接触区域及动作预算，先测试裸爪与固定库。
2. 用人工设计的参考件验证同一机械臂可以独立拿起和使用工具。若裸爪或固定工具库合规完成，移出主评测。
3. 智能体提交工具几何。设计冻结后由环境把工具放在出件区，机械臂自行拾取、操作并撤开。仿真出件省略物理打印时间，真实制造需单列。
4. 独立裁判记录接触、目标进度、稳定性与违例。按任务家族等权计算端到端成功率。

## 仓库内容

| 路径 | 用途 |
|---|---|
| [LabAssets.html](LabAssets.html) | 下载后在浏览器打开，可离线搜索 10 套 Rigyd 资产、6 套 ChemLab 转换件和 5 套自建仿件 |
| [packages/](packages/) · [unpack.py](unpack.py) | 带 SHA-256 校验的模型 ZIP，按相对路径展开至 assets/ |
| [audit.json](audit.json) · [audit.py](audit.py) | 根层、坐标系、刚体、关节、碰撞体路径 |
| [tasks.json](tasks.json) · [dev.json](dev.json) | 仅 D0 校准，30 个种子 × 4 种方法，共 120 行，不计入主榜 |
| [build.py](build.py) · [reference.json](reference.json) | 生成含 FR3 的工作台和双销校准件 |
| [propose.py](propose.py) · [tip.scad](tip.scad) | 按实际孔阵列生成的指套概念件，属于人工安装的附加赛道 |
| [score.py](score.py) · [test.py](test.py) | 可信记录器输出的离线评分示例及合成日志测试 |

实验限定为空载、断电、常温机械仿件。上游资产具有独立许可，详见 [NOTICE.md](NOTICE.md)。
