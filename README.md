# LabToolBench

**Benchmarking autonomous tool design and use for laboratory manipulation**

当平行夹爪和固定工具库都无法完成操作时，单臂机器人能否设计出新工具，从工作台上拿起它，并通过真实接触完成目标？

[评测协议](docs/benchmark.md) · [任务设计](docs/suites.md) · [模型包](packages/) · [资产索引](catalog.json) · [来源与许可](NOTICE.md)

## 在 Isaac Sim 中播放整机操作

配置好 `LABTOOL_PYTHON` 后运行。默认依次演示四种工具如何把目标送到仪器的工作位置。第二条只循环管式炉，第三条播放完整十项。

```bash
python3 -m labtool guide --task core
python3 -m labtool guide --task I9
python3 -m labtool guide --task all
```

固定镜头展示整机。白色箭头跟随青色目标，橙色工具在落位后撤开，底部显示中文步骤。FR3 保持静止。点 FR3 切到工作台全景，加 `--english` 使用英文。

| 默认顺序 | 一项核心动作 | 原装夹爪的困难 | 简单工具 |
|---|---|---|---|
| I9 管式炉 | 将空瓷舟推至冷炉管中央 | 手掌进不了管，手指够不到中央 | 有握柄的直推杆 |
| I5 多功能酶标仪 | 将空孔板放平在伸出的板托上 | 孔板短边 85.48 mm，超过 80 mm 开口 | 一对外扩指套 |
| I8 荧光光谱仪 | 将滤光片装到发射光路上 | 竖直夹持到底时掌部会碰上盖 | 一对细长指套 |
| I1 红外光谱仪 | 将透射样片送入卡座并对准光路 | 居中夹持到底时掌部会碰卡座 | 利用片框上孔的薄钩 |

**目前有四项工具可行性演示，主榜仍为零项。** 离线接触测试覆盖工具与工作部件，尚未跑完整 FR3 裸爪对照和自主造工具实验。I9 的几何限制最明确。其余三项在理想对齐后直接释放也可能落位，必须继续检验这种捷径。

`all` 另含六项备选演示。I3 换加热块和 I6 取搅拌子偏辅助操作。I4 显微镜夹片仍靠动画开合。I7 放置 XRD 空白样片、I10 晶圆对中和 I11 放置量热仪空盘尚缺接触验证。I2 已移除。

[十项操作的几何依据、接触测试、反例和出处](docs/instrument_screen.md) · [整机 USD](guide_assets/) · [参考工具几何](labtool/assist.py)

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
