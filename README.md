# LabToolBench

**Benchmarking autonomous tool design and use for laboratory manipulation**

当平行夹爪和固定工具库都无法完成操作时，单臂机器人能否设计出新工具，从工作台上拿起它，并通过真实接触完成目标？

[评测协议](docs/benchmark.md) · [任务设计](docs/suites.md) · [模型包](packages/) · [资产索引](catalog.json) · [来源与许可](NOTICE.md)

> **Isaac Sim 5.1 / 6.1 验收分支**　15 个 FR3 仪器工作台和静态检查已就绪。新增关节运动诊断、D0 参考工具试跑、物理步记录和复算。两个运行端均待工作站物理验证。11 项任务处于开发阶段，4 套资产仅作研究储备。主榜暂无通过物理准入的任务。

![LabToolBench 实验室仪器与器具总览，含 6 套仪器模型、5 套光学接口仿件和 4 套储备模型](docs/instruments.png)

## 新增仪器的准入条件

新增任务先用当前 FR3 的手指碰撞体检查入口和目标，再做独立的裸爪、固定工具库、人工专用工具试验。具体阈值和反例见[任务清单](docs/suites.md)。单次合规裸爪成功即淘汰。以下五项是原创机械接口仿件，均已通过静态筛查。它们不代表市售机型的操作结构。

| 开发场景 | 目标 | 入口窄边 | 目标深度 |
|---|---|---:|---:|
| [T7 分光光度计](lab_uv_vis_fixture.usda) | 推移滤片选择滑块 | 9 mm | 64 mm |
| [T8 旋光仪](lab_polarimeter_fixture.usda) | 将检偏器调节盘转至 45° | 12 mm | 64 mm |
| [T9 双通道光学比较仪](lab_optical_comparator_fixture.usda) | 同步压下两侧回弹限位件 | 10 mm × 两孔 | 64 mm |
| [T10 荧光分光光度计](lab_fluorometer_fixture.usda) | 三点异深同步按压 | 10 mm × 三孔 | 56 / 64 / 58 mm |
| [T11 双单色仪](lab_monochromator_fixture.usda) | 同步推移两枚回弹滑块 | 9 mm × 两槽 | 64 mm |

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

FR3 位于 `/World/FR3`，底座在桌面原点，机械臂朝 +X 伸出。仪器参考点为 (0.48, 0, 0) m，原模型绕 Z 轴转 −90°，使原本朝 −Y 的面板正对机器人。末端朝下，初始指间距约 64 mm。详见 [FR3 配置](robots/fr3/README.md)。

也可打开 [D0.usda](D0.usda)，查看带两个凹槽的同步按压校准台和独立双销工具。此场景不依赖资产包。10 套上游仪器场景需先解包。5 套自建仿件可直接打开。只需一套时可以运行 `python unpack.py lab_dry_block_heater`。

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
| [LabAssets.html](LabAssets.html) | 下载后在浏览器打开，可离线搜索 10 套 Rigyd 资产和 5 套自建仿件 |
| [packages/](packages/) · [unpack.py](unpack.py) | 带 SHA-256 校验的原始 ZIP，按相对路径展开至 assets/ |
| [audit.json](audit.json) · [audit.py](audit.py) | 根层、坐标系、刚体、关节、碰撞体路径 |
| [tasks.json](tasks.json) · [dev.json](dev.json) | 11 个仪器候选、1 个校准任务，30 个种子 × 4 种方法，共 1,440 行计划 |
| [build.py](build.py) · [reference.json](reference.json) | 生成含 FR3 的工作台和双销校准件 |
| [propose.py](propose.py) · [tip.scad](tip.scad) | 按实际孔阵列生成的指套概念件，属于人工安装的附加赛道 |
| [score.py](score.py) · [test.py](test.py) | 可信记录器输出的离线评分示例及合成日志测试 |

实验限定为空载、断电、常温机械仿件。上游资产具有独立许可，详见 [NOTICE.md](NOTICE.md)。
