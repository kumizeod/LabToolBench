# LabToolBench

**Benchmarking autonomous tool design and use for laboratory manipulation**

当平行夹爪和固定工具库都无法完成操作时，单臂机器人能否设计出新工具，从工作台上拿起它，并通过真实接触完成目标？

[评测协议](docs/benchmark.md) · [任务设计](docs/suites.md) · [模型包](packages/) · [资产索引](catalog.json) · [来源与许可](NOTICE.md)

> **开发版 v0.2**　已在 20 个仪器场景中加入固定底座的 Franka Research 3 和 Franka Hand，提供场景、工具几何示例、公开试验计划与离线评分。尚未集成机械臂控制器、Isaac Lab 环境和 PhysX 轨迹记录器。六项仪器任务仍在候选阶段，未产生成功率或工具必要性结论。

![LabToolBench 仪器分类总览，按 9 类用途展示 16 套模型](docs/overview.png)

*图中展示的是 [Isaac 验收分支](https://github.com/kumizeod/LabToolBench/tree/codex/isaac-preflight) 的 16 套模型及评测进度，与本分支的 20 个场景清单不同。模型渲染经过简化，来源与许可见[署名说明](NOTICE.md)。*

## 快速开始

使用 Python 3.10 或更新版本，在仓库根目录运行以下命令。解包仅使用标准库，模型已随仓库提供。

```bash
git clone https://github.com/kumizeod/LabToolBench.git
cd LabToolBench
python unpack.py
python test.py
```

在 Isaac Sim 中直接打开仓库根目录的 [lab_compound_microscope.usda](lab_compound_microscope.usda) 或任一 `lab_*.usda`。选择相机 `/World/Overview` 查看全景。单独打开 assets 中的原始仪器文件不会显示机械臂。

FR3 位于 `/World/FR3`，底座在桌面原点，机械臂朝 +X 伸出。仪器参考点为 (0.48, 0, 0) m，原模型绕 Z 轴转 −90°，使原本朝 −Y 的面板正对机器人。末端朝下，初始指间距约 64 mm。详见 [FR3 配置](robots/fr3/README.md)。

也可打开 [D0.usda](D0.usda)，查看带两个凹槽的同步按压校准台和独立双销工具。此场景不依赖资产包。打开仪器场景前，先运行上面的解包命令。只需一套时可以运行 `python unpack.py lab_dry_block_heater`。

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
python build.py lab_analytical_balance
python build.py D0 reference.json
python propose.py
python plan.py
python test.py
```

## 如何评测

1. 冻结机械臂、夹爪、场景、允许接触区域及动作预算，先测试裸爪与固定库。
2. 用人工设计的参考件验证同一机械臂可以独立拿起和使用工具。若原有方式已成功，任务转入对照组。
3. 智能体提交工具几何。设计冻结后由环境把工具放在出件区，机械臂自行拾取、操作并撤开。仿真出件省略物理打印时间，真实制造需单列。
4. 独立裁判记录接触、目标进度、稳定性与违例。按任务家族等权计算端到端成功率。

## 仓库内容

| 路径 | 用途 |
|---|---|
| [LabAssets.html](LabAssets.html) | 下载后在浏览器打开，可离线搜索 20 套 Rigyd 资产与 203 个 ChemLab 型号 |
| [packages/](packages/) · [unpack.py](unpack.py) | 带 SHA-256 校验的原始 ZIP，按相对路径展开至 assets/ |
| [audit.json](audit.json) · [audit.py](audit.py) | 根层、坐标系、刚体、关节、碰撞体路径 |
| [tasks.json](tasks.json) · [dev.json](dev.json) | 6 个仪器候选、2 个对照、1 个校准任务，30 个种子 × 4 种方法，共 1,080 行计划 |
| [build.py](build.py) · [reference.json](reference.json) | 生成含 FR3 的工作台和双销校准件 |
| [propose.py](propose.py) · [tip.scad](tip.scad) | 按实际孔阵列生成的指套概念件，属于人工安装的附加赛道 |
| [score.py](score.py) · [test.py](test.py) | 可信记录器输出的离线评分示例及合成日志测试 |

实验限定为空载、断电、常温机械仿件。上游资产具有独立许可，详见 [NOTICE.md](NOTICE.md)。
