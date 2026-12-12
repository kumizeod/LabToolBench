# 在 Isaac Sim 6.1 工作站上验收

5.1 用户请参阅 [5.1 启动说明](isaac51.md)。本分支提供单环境诊断入口。主机命令使用 Python 3.10+ 标准库，将 Kit 放在独立子进程中。无需安装 Isaac Lab 的训练依赖。运行端使用 Isaac Sim 6.1 Core Experimental、SimulationManager 和 PhysX。代码尚待在 6.1 工作站实测，所有诊断均标记为 ranking=false。

## 1. 首次启动

在已有 Isaac Sim 6.1 Python 环境中进入仓库根目录。若要从普通 Python 启动另一个解释器，先配置下面的路径，按本机安装位置替换。

```bash
# Linux 独立安装示例。若当前 python 已能导入 isaacsim，可跳过。
export LABTOOL_PYTHON="$HOME/isaacsim/python.sh"
export LABTOOL_ISAAC_VERSION=6.1
python -m labtool first-run --gui
```

无桌面的服务器使用 `python -m labtool first-run`。Windows PowerShell 独立安装示例为 `$env:LABTOOL_PYTHON="C:\\isaacsim\\python.bat"`。解释器优先级为 LABTOOL_PYTHON、LABSIM_PYTHON、ISAAC_SIM_PATH 下的启动脚本、当前 Python。若旧变量指向其他版本，用 LABTOOL_PYTHON 覆盖。不要把独立 usd-core 装进 Isaac 环境。

first-run 按顺序解包并校验 10 个 ZIP 和 5 份自建 USD、跑离线测试、探测解释器、在 T2 显微镜场景测试 FR3 回位、在 D0 尝试抓取参考工具和同步按键。任一阶段失败就停止。每个仿真阶段单独启动和退出 Kit，首次加载可能较慢。输出位于 outputs/first-时间/smoke 和 demo。显式 --output 需要新目录。

## 2. 单项排查

```bash
python -m labtool prepare
python -m labtool doctor
python -m labtool list
python -m labtool smoke --task T2 --gui --output outputs/check-t2
python -m labtool smoke --task T9 --gui --output outputs/check-t9
python -m labtool demo --seed 0 --headless --output outputs/d0-0
python -m labtool replay outputs/d0-0
```

| 阶段 | 通过依据 | 失败时首先检查 |
|---|---|---|
| prepare | 原始包哈希、解压文件与离线评分测试通过 | 仓库下载是否完整、是否手改了解压目录 |
| doctor | 可发现 Isaac Python 模块，指定 6.1 时检查版本是否相符 | 解释器实际路径、旧环境变量；版本空值只代表未能从包元数据读取 |
| smoke | 3 秒内关节 1 运动约 4°、双指开合、回到初始位置 | kit.log、error.txt、runtime.json 中的关节顺序和物理步长 |
| demo | 双指夹持且抬起工具，接触两键并在末尾保持至少 0.5 秒，每键行程至少 6 mm | trace.jsonl 中各阶段的请求值、实测值、接触对、工具位姿与按键行程 |
| replay | 可离线重算完整记录，拒绝缺帧、错误步序和参考轨迹不匹配 | 使用生成记录时的代码版本 |

退出码 0 代表命令完成，1 表示运动或演示未通过，2 表示启动或记录错误。replay 仅表示复算成功，任务结果看 task_success。smoke 的 task_success 固定为 null。doctor 不会启动 Kit，无法验证显卡与驱动。命令行的 --gui 只控制显示，不负责录制视频。

## 3. 运行假设

- 在干净的 Kit 进程中打开 USD，使用临时 session layer。FR3 关闭重力作为理想补偿，工具保持自由刚体。单场景 CPU PhysX，240 Hz，GUI 可使用 GPU 渲染。工具无吸附和固定约束。双指与手臂使用关节位置目标，指令由物理步前回调发出，步后采集反馈。
- D0 固定使用仓库的 48 mm 双销参考件。seed 0 使用原始工具位置，1–29 对平面位置做确定性扰动，参考轨迹使用真值。双销工具和按钮间隙较小，运行时使用 0.5 mm 接触偏移。此配置未校准摩擦、跟踪误差和接触稳定性。单次真实抓取失败是有效结果。
- T7–T11 在启动运动前复核入口与手指几何，接触偏移设为 0.5 mm。各场景的 smoke 仅检查控制。D0 是参考工具校准，不测自主几何生成。六项上游模型任务与五项自建接口任务仍需准入，尚无策略排行榜或 Isaac Lab 向量化训练接口。不要将离线运动学误差写成实际执行精度。
- 反馈运行问题时保留 run.json、runtime.json、result.json 和 kit.log，出错时加上 error.txt。日志含机器路径，分享前请去除敏感信息。

## 4. 在无 GPU 的独立环境复查

```bash
python -m pip install -r requirements.txt
python -m labtool prepare
python -m labtool check
```

check 按 USD 关节坐标独立计算 30 组参考轨迹的末端位姿并验证关节限位，另做新增任务入口与手指碰撞几何检查、场景静态检查和合成日志回归。以上命令在独立几何环境运行。

[Isaac Sim 6.1 Prims](https://docs.isaacsim.omniverse.nvidia.com/6.1.0/py/source/extensions/isaacsim.core.experimental.prims/docs/index.html) · [Simulation Manager](https://docs.isaacsim.omniverse.nvidia.com/6.1.0/py/source/extensions/isaacsim.core.simulation_manager/docs/index.html) · [Stage and timeline](https://docs.isaacsim.omniverse.nvidia.com/6.1.0/py/source/extensions/isaacsim.core.experimental.utils/docs/index.html)
